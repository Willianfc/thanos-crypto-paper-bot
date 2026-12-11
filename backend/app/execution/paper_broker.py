"""Broker virtual — ordens, execuções e contabilidade em modo PAPER.

- Ordens STOP virtuais (BUYSTOP/SELLSTOP equivalentes): disparam quando o
  preço real cruza o trigger — BUYSTOP quando `ask >= trigger`, SELLSTOP
  quando `bid <= trigger` (spec §3.2: Bid/Ask, não last).
- Fills usam o lado real do spread + slippage configurável.
- Toda operação gera ledger + estado persistido; `idempotency_key` impede
  duplicação por repetição de evento (spec §8).
- Nunca cria posição sem registro; nunca fecha antes de contabilizar custos.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.exchange.contracts import ContractSpec
from app.exchange.market_data import MarketDataCache
from app.execution import accounting
from app.execution.portfolio import DIR_SIGN, liquidation_triggered, mark_price_for_close
from app.execution.risk_manager import RiskManager
from app.models import (
    AssetStats,
    Basket,
    BasketStatus,
    CloseReason,
    Entry,
    EntryStatus,
    EntryStopHistory,
    ExecLog,
    LedgerKind,
    Order,
    OrderKind,
    OrderStatus,
    utcnow,
)

log = logging.getLogger(__name__)


class PaperBroker:
    def __init__(
        self,
        specs: dict[str, ContractSpec],
        cache: MarketDataCache,
        risk: RiskManager | None = None,
        settings: Settings | None = None,
    ):
        self.specs = specs
        self.cache = cache
        self.s = settings or get_settings()
        self.risk = risk or RiskManager(self.s)

    # ---------------- cotações ----------------

    def quote(self, symbol: str):
        return self.cache.get(symbol)

    def fresh(self, symbol: str) -> bool:
        return self.cache.is_fresh(symbol)

    def portfolio_state(self, session: Session, bot_id: int):
        from app.execution.portfolio import compute_state
        return compute_state(session, bot_id, self.specs, self.cache,
                             accounting.get_balance(session, bot_id))

    def _slippage(self, spec: ContractSpec) -> Decimal:
        return self.s.slippage_ticks * spec.tick_size

    # ---------------- ordens ----------------

    def place_stop_entry(
        self,
        session: Session,
        bot_id: int,
        symbol: str,
        side: str,                    # "long" → BUYSTOP | "short" → SELLSTOP
        trigger_price: Decimal,
        size_contracts: int,
        basket_id: int | None = None,
        idempotency_key: str | None = None,
    ) -> Order:
        spec = self.specs[symbol]
        order = Order(
            bot_id=bot_id,
            symbol=symbol,
            basket_id=basket_id,
            side=side,
            kind=OrderKind.STOP_ENTRY.value,
            status=OrderStatus.PENDING.value,
            trigger_price=spec.round_price(trigger_price),
            size_contracts=size_contracts,
            idempotency_key=idempotency_key,
        )
        if idempotency_key:
            existing = session.execute(
                select(Order).where(Order.idempotency_key == idempotency_key)
            ).scalar_one_or_none()
            if existing:
                return existing
        session.add(order)
        session.flush()
        return order

    def move_pending(self, session: Session, order: Order, new_trigger: Decimal) -> bool:
        spec = self.specs[order.symbol]
        rounded = spec.round_price(new_trigger)
        if rounded == Decimal(str(order.trigger_price)):
            return False
        order.trigger_price = rounded
        session.flush()
        return True

    def cancel_order(self, session: Session, order: Order, reason: str = "cancelled") -> None:
        order.status = OrderStatus.CANCELLED.value
        session.flush()

    def reject_order(self, session: Session, bot_id: int, symbol: str, side: str,
                     size: int, trigger: Decimal | None, reason: str) -> Order:
        order = Order(
            bot_id=bot_id, symbol=symbol, side=side,
            kind=OrderKind.STOP_ENTRY.value, status=OrderStatus.REJECTED.value,
            trigger_price=trigger, size_contracts=size, reject_reason=reason,
        )
        session.add(order)
        self.risk.log_reject(session, bot_id, "order_rejected",
                             {"symbol": symbol, "side": side, "size": size, "reason": reason})
        session.flush()
        return order

    # ---------------- engine de tick ----------------

    def on_tick(self, session: Session, bot_id: int, symbol: str) -> None:
        """Avalia triggers de pendentes, SL/TP individuais e liquidação.

        Ordem dos eventos por tick: liquidação → SL/TP individuais → triggers
        de novas entradas. Determinístico e sem lookahead.
        """
        spec = self.specs.get(symbol)
        q = self.cache.get(symbol)
        if spec is None or q is None or not self.cache.is_fresh(symbol):
            return

        self._check_liquidations(session, bot_id, symbol, spec, q.bid, q.ask)
        self._check_entry_stops(session, bot_id, symbol, spec, q.bid, q.ask)
        self._check_pending_triggers(session, bot_id, symbol, spec, q.bid, q.ask)

    def _check_pending_triggers(self, session: Session, bot_id: int, symbol: str,
                                spec: ContractSpec, bid: Decimal, ask: Decimal) -> None:
        pendings = session.execute(
            select(Order).where(
                Order.bot_id == bot_id,
                Order.symbol == symbol,
                Order.status == OrderStatus.PENDING.value,
            ).order_by(Order.id)
        ).scalars()
        slip = self._slippage(spec)
        for o in pendings:
            if o.side == "long" and ask >= Decimal(str(o.trigger_price)):
                self._fill_entry(session, o, spec, ask + slip)
            elif o.side == "short" and bid <= Decimal(str(o.trigger_price)):
                self._fill_entry(session, o, spec, bid - slip)

    def _fill_entry(self, session: Session, order: Order, spec: ContractSpec, price: Decimal) -> None:
        from app.execution.portfolio import compute_state
        state = compute_state(session, order.bot_id, self.specs, self.cache,
                              accounting.get_balance(session, order.bot_id))
        decision = self.risk.check_order(
            session, order.bot_id, spec, price, order.size_contracts, state)
        if not decision.allowed:
            order.status = OrderStatus.REJECTED.value
            order.reject_reason = decision.reason
            self.risk.log_reject(session, order.bot_id, "fill_rejected",
                                 {"order_id": order.id, "reason": decision.reason})
            session.flush()
            return

        basket = self._ensure_basket(session, order)
        margin = spec.margin_initial(price, order.size_contracts, self.s.leverage)
        notional = spec.notional(price, order.size_contracts)
        fee = notional * self.s.taker_fee_rate

        entry = Entry(
            bot_id=order.bot_id,
            basket_id=basket.id,
            symbol=order.symbol,
            direction=order.side,
            qty_original=order.size_contracts,
            qty_remaining=order.size_contracts,
            entry_price=price,
            margin_allocated=margin,
            origin_order_id=order.id,
        )
        session.add(entry)
        session.flush()
        order.status = OrderStatus.FILLED.value
        order.filled_at = utcnow()
        order.fill_price = price
        order.basket_id = basket.id

        accounting.record(session, order.bot_id, LedgerKind.FEE, -fee,
                          ref_type="entry", ref_id=str(entry.id), note="taker fee open")
        session.flush()

    def _ensure_basket(self, session: Session, order: Order) -> Basket:
        if order.basket_id:
            b = session.get(Basket, order.basket_id)
            if b and b.status == BasketStatus.OPEN.value:
                return b
        b = session.execute(
            select(Basket).where(
                Basket.bot_id == order.bot_id,
                Basket.symbol == order.symbol,
                Basket.direction == order.side,
                Basket.status == BasketStatus.OPEN.value,
            )
        ).scalar_one_or_none()
        if b is None:
            b = Basket(bot_id=order.bot_id, symbol=order.symbol, direction=order.side)
            session.add(b)
            session.flush()
        return b

    def _check_entry_stops(self, session: Session, bot_id: int, symbol: str,
                           spec: ContractSpec, bid: Decimal, ask: Decimal) -> None:
        entries = session.execute(
            select(Entry).where(
                Entry.bot_id == bot_id,
                Entry.symbol == symbol,
                Entry.status == EntryStatus.OPEN.value,
            ).order_by(Entry.id)
        ).scalars()
        for e in entries:
            if e.direction == "long":
                if e.stop_loss and bid <= Decimal(str(e.stop_loss)):
                    self.close_entry(session, e, Decimal(str(e.stop_loss)), CloseReason.INDIVIDUAL_STOP)
                    continue
                if e.take_profit and bid >= Decimal(str(e.take_profit)):
                    self.close_entry(session, e, Decimal(str(e.take_profit)), CloseReason.INDIVIDUAL_STOP)
            else:
                if e.stop_loss and ask >= Decimal(str(e.stop_loss)):
                    self.close_entry(session, e, Decimal(str(e.stop_loss)), CloseReason.INDIVIDUAL_STOP)
                    continue
                if e.take_profit and ask <= Decimal(str(e.take_profit)):
                    self.close_entry(session, e, Decimal(str(e.take_profit)), CloseReason.INDIVIDUAL_STOP)

    def _check_liquidations(self, session: Session, bot_id: int, symbol: str,
                            spec: ContractSpec, bid: Decimal, ask: Decimal) -> None:
        entries = session.execute(
            select(Entry).where(
                Entry.bot_id == bot_id,
                Entry.symbol == symbol,
                Entry.status == EntryStatus.OPEN.value,
            )
        ).scalars()
        for e in entries:
            if liquidation_triggered(e, spec, bid, ask):
                mark = mark_price_for_close(e.direction, bid, ask)
                self.close_entry(session, e, mark, CloseReason.LIQUIDATION,
                                 status=EntryStatus.LIQUIDATED.value)

    # ---------------- fechamentos ----------------

    def close_entry(self, session: Session, entry: Entry, price: Decimal,
                    reason: CloseReason | str, qty: int | None = None,
                    status: str = EntryStatus.CLOSED.value) -> Decimal:
        """Fecha `qty` contratos (default: restante) com contabilidade completa."""
        spec = self.specs[entry.symbol]
        reason_v = reason.value if isinstance(reason, CloseReason) else reason
        qty_close = qty or entry.qty_remaining
        if qty_close <= 0 or qty_close > entry.qty_remaining:
            raise ValueError(f"qty inválida p/ fechamento: {qty_close}")

        pnl = spec.pnl(DIR_SIGN[entry.direction], Decimal(str(entry.entry_price)), price, qty_close)
        notional = spec.notional(price, qty_close)
        fee = notional * self.s.taker_fee_rate

        accounting.record(session, entry.bot_id, LedgerKind.REALIZED_PNL, pnl,
                          ref_type="entry", ref_id=str(entry.id), note=reason_v)
        accounting.record(session, entry.bot_id, LedgerKind.FEE, -fee,
                          ref_type="entry", ref_id=str(entry.id), note="taker fee close")

        # libera margem proporcional e contabiliza na entrada
        margin_release = Decimal(str(entry.margin_allocated)) * qty_close / entry.qty_remaining
        entry.margin_allocated = Decimal(str(entry.margin_allocated)) - margin_release
        entry.qty_remaining -= qty_close
        entry.realized_pnl = Decimal(str(entry.realized_pnl)) + pnl - fee
        if entry.qty_remaining == 0:
            entry.status = status
            entry.closed_at = utcnow()
            entry.close_price = price
            entry.close_reason = reason_v
        session.flush()

        self._update_stats(session, entry, pnl - fee)
        self._maybe_close_basket(session, entry.basket_id)
        return pnl - fee

    def close_basket(self, session: Session, basket: Basket, reason: CloseReason | str) -> None:
        """Fecha todas as entradas da cesta + pendentes da direção (f0_2)."""
        reason_v = reason.value if isinstance(reason, CloseReason) else reason
        q = self.cache.get(basket.symbol)
        if q is None:
            return
        entries = session.execute(
            select(Entry).where(
                Entry.basket_id == basket.id,
                Entry.status == EntryStatus.OPEN.value,
            )
        ).scalars()
        for e in entries:
            mark = mark_price_for_close(e.direction, q.bid, q.ask)
            self.close_entry(session, e, mark, reason_v)
        self._cancel_pendings(session, basket.bot_id, basket.symbol, basket.direction)
        session.flush()
        self._maybe_close_basket(session, basket.id, force_reason=reason_v)

    def close_direction(self, session: Session, bot_id: int, symbol: str,
                        direction: str, reason: CloseReason | str) -> None:
        """f0_2(1|-1): fecha todas as posições + pendente da direção."""
        baskets = session.execute(
            select(Basket).where(
                Basket.bot_id == bot_id,
                Basket.symbol == symbol,
                Basket.direction == direction,
                Basket.status == BasketStatus.OPEN.value,
            )
        ).scalars()
        for b in baskets:
            self.close_basket(session, b, reason)
        self._cancel_pendings(session, bot_id, symbol, direction)

    def close_all(self, session: Session, bot_id: int, symbol: str,
                  reason: CloseReason | str) -> None:
        """f0_2(0): ambas as direções."""
        self.close_direction(session, bot_id, symbol, "long", reason)
        self.close_direction(session, bot_id, symbol, "short", reason)

    def _cancel_pendings(self, session: Session, bot_id: int, symbol: str, direction: str) -> None:
        pendings = session.execute(
            select(Order).where(
                Order.bot_id == bot_id,
                Order.symbol == symbol,
                Order.side == direction,
                Order.status == OrderStatus.PENDING.value,
            )
        ).scalars()
        for o in pendings:
            o.status = OrderStatus.CANCELLED.value
        session.flush()

    def _maybe_close_basket(self, session: Session, basket_id: int,
                            force_reason: str | None = None) -> None:
        basket = session.get(Basket, basket_id)
        if basket is None or basket.status != BasketStatus.OPEN.value:
            return
        remaining = session.execute(
            select(func.count(Entry.id)).where(
                Entry.basket_id == basket.id,
                Entry.status == EntryStatus.OPEN.value,
            )
        ).scalar_one()
        if remaining == 0:
            basket.status = BasketStatus.CLOSED.value
            basket.closed_at = utcnow()
            if force_reason:
                basket.close_reason = force_reason
            total = session.execute(
                select(func.coalesce(func.sum(Entry.realized_pnl), 0)).where(
                    Entry.basket_id == basket.id)
            ).scalar_one()
            basket.realized_pnl = total
            session.flush()

    def update_entry_stop(self, session: Session, entry: Entry,
                          new_sl: Decimal | None, new_tp: Decimal | None, reason: str) -> None:
        session.add(EntryStopHistory(
            entry_id=entry.id,
            old_sl=entry.stop_loss, new_sl=new_sl,
            old_tp=entry.take_profit, new_tp=new_tp,
            reason=reason,
        ))
        entry.stop_loss = new_sl
        entry.take_profit = new_tp
        session.flush()

    # ---------------- estatísticas ----------------

    def _update_stats(self, session: Session, entry: Entry, net_pnl: Decimal) -> None:
        stats = session.execute(
            select(AssetStats).where(
                AssetStats.bot_id == entry.bot_id,
                AssetStats.symbol == entry.symbol,
            )
        ).scalar_one_or_none()
        if stats is None:
            stats = AssetStats(bot_id=entry.bot_id, symbol=entry.symbol)
            session.add(stats)
            session.flush()
        if entry.qty_remaining == 0:
            stats.trades += 1
            if net_pnl > 0:
                stats.wins += 1
                stats.cur_loss_streak = 0
            else:
                stats.losses += 1
                stats.cur_loss_streak += 1
                stats.max_loss_streak = max(stats.max_loss_streak, stats.cur_loss_streak)
            if entry.closed_at and entry.opened_at:
                stats.total_duration_s += int((entry.closed_at - entry.opened_at).total_seconds())
        stats.realized_pnl = Decimal(str(stats.realized_pnl)) + net_pnl
        session.flush()

    def log(self, session: Session, bot_id: int | None, level: str,
            source: str, message: str, context: dict | None = None) -> None:
        session.add(ExecLog(bot_id=bot_id, level=level, source=source,
                            message=message, context=context or {}))
        getattr(log, level.lower(), log.info)("%s: %s", source, message)
