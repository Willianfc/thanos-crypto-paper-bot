"""ThanosStrategy — port fiel do `start()` do MQL4 (análise §3–§7).

Ordem de avaliação por tick (espelha o original):
1. Estado das cestas (basket.direction_state)
2. SL/TP individuais de configuração (linhas 393–412)
3. Trailing (modo off/compat/corrected)
4. Fechamentos: alvo por direção → combinado em drawdown → stop de perda
5. Flags de bloqueio por Maximum_allowed_loss
6. RSI (gate da 1ª entrada)
7. Novas pendentes + reposicionamento das existentes
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Callable

from sqlalchemy.orm import Session

from app.exchange.contracts import ContractSpec, ConversionPolicy
from app.exchange.market_data import Quote
from app.execution.paper_broker import PaperBroker
from app.models import CloseReason, Entry
from app.strategies.thanos import grid, sizing, signals, trailing
from app.strategies.thanos.basket import DirectionState, direction_state
from app.strategies.thanos.config import ThanosParams

CandleProvider = Callable[[str, int, int], list[trailing.Candle]]


@dataclass
class StrategyContext:
    session: Session
    bot_id: int
    symbol: str
    spec: ContractSpec
    quote: Quote
    broker: PaperBroker
    candles: CandleProvider
    now: datetime


@dataclass
class TickResult:
    actions: list[str] = field(default_factory=list)


class ThanosStrategy:
    def __init__(self, params: ThanosParams | None = None,
                 policy: ConversionPolicy | None = None):
        self.p = params or ThanosParams()
        self.policy = policy or ConversionPolicy()
        # init() do original: distâncias ≥ STOPLEVEL (linhas 68–75)
        if self.p.Distance_between_orders < self.p.stop_level_points:
            self.p.Distance_between_orders = self.p.stop_level_points
        if self.p.First_step < self.p.stop_level_points:
            self.p.First_step = self.p.stop_level_points

    # ---------------- tick principal ----------------

    def on_tick(self, ctx: StrategyContext) -> TickResult:
        res = TickResult()
        p, pv = self.p, self._pv(ctx)
        s, quote = ctx.session, ctx.quote

        long = direction_state(s, ctx.bot_id, ctx.symbol, "long", ctx.spec, quote)
        short = direction_state(s, ctx.bot_id, ctx.symbol, "short", ctx.spec, quote)

        # --- SL/TP individuais (linhas 393–412) ---
        self._apply_static_sl_tp(ctx, long, pv)
        self._apply_static_sl_tp(ctx, short, pv)

        # --- trailing ---
        if p.trailing_mode != "off":
            self._apply_trailing(ctx, long, short, pv)

        # --- fechamentos (linhas 455–503) ---
        closed = self._evaluate_closing(ctx, long, short, pv, res)
        if closed:
            return res

        long_blocked = long.profit <= -p.Maximum_allowed_loss
        short_blocked = short.profit <= -p.Maximum_allowed_loss

        # --- RSI só quando uma direção está vazia (linha 504) ---
        rsi_value = None
        if long.count == 0 or short.count == 0:
            rsi_value = self._rsi(ctx)

        hours_ok = signals.trading_hours_ok(ctx.now.hour, int(p.StartHour), int(p.EndHour))

        # --- novas pendentes ---
        self._maybe_place(ctx, long, rsi_value, hours_ok, pv, res, long_blocked)
        self._maybe_place(ctx, short, rsi_value, hours_ok, pv, res, short_blocked)

        # --- reposicionamento (linhas 559–578) ---
        self._maybe_move(ctx, long, pv, res)
        self._maybe_move(ctx, short, pv, res)
        return res

    # ---------------- peças ----------------

    def _pv(self, ctx: StrategyContext) -> Decimal:
        return self.p.point_value if self.p.point_value is not None \
            else self.policy.point_value(ctx.spec)

    def _apply_static_sl_tp(self, ctx: StrategyContext, st: DirectionState, pv: Decimal) -> None:
        p = self.p
        stop = p.Stoploss * pv
        take = p.Takeprofit * pv
        min_dist = p.stop_level_points * pv
        for e in st.entries:
            new_sl, new_tp = e.stop_loss, e.take_profit
            entry_price = Decimal(str(e.entry_price))
            if e.direction == "long":
                if e.stop_loss is None and stop and stop >= min_dist:
                    new_sl = entry_price - stop
                if e.take_profit is None and take and take >= min_dist:
                    new_tp = entry_price + take
            else:
                if e.stop_loss is None and stop and stop >= min_dist:
                    new_sl = entry_price + stop
                if e.take_profit is None and take and take >= min_dist:
                    new_tp = entry_price - take
            if new_sl != e.stop_loss or new_tp != e.take_profit:
                ctx.broker.update_entry_stop(ctx.session, e, new_sl, new_tp, "static_sltp")

    def _trailing_candles(self, ctx: StrategyContext) -> list[trailing.Candle]:
        tf_s = trailing._tf_seconds(self.p.Timeframe_fractals_or_candles, self.p.tf_default_s)
        return ctx.candles(ctx.symbol, tf_s, 500)

    def _apply_trailing(self, ctx: StrategyContext, long: DirectionState,
                        short: DirectionState, pv: Decimal) -> None:
        p, q, s = self.p, ctx.quote, ctx.session
        candles = self._trailing_candles(ctx)
        for st, ref in ((long, q.bid), (short, q.ask)):
            if not st.entries:
                continue
            cand = trailing.sl_candidate(p, st.direction, candles, ref, pv)
            if cand is None:
                continue
            for e in st.entries:
                cur_sl = Decimal(str(e.stop_loss)) if e.stop_loss is not None else None
                if p.trailing_mode == "compat":
                    avg = st.avg_price
                    if avg is None:
                        continue
                    ok = trailing.compat_apply_long(p, cand, cur_sl or Decimal(0), avg, q.bid, pv) \
                        if st.direction == "long" else \
                        trailing.compat_apply_short(p, cand, cur_sl, avg, q.ask, pv)
                else:  # corrected
                    ok = trailing.corrected_apply(
                        p, st.direction, cand, cur_sl,
                        Decimal(str(e.entry_price)), q.bid, q.ask, pv)
                if ok:
                    ctx.broker.update_entry_stop(s, e, cand, e.take_profit,
                                                 f"trailing_{p.trailing_mode}")

    def _evaluate_closing(self, ctx: StrategyContext, long: DirectionState,
                          short: DirectionState, pv: Decimal, res: TickResult) -> bool:
        p, s = self.p, ctx.session
        b = ctx.broker
        # alvos por direção (linhas 455–465): fixo ou auto-calculado
        if p.Auto_calculated_profit == 0:
            long_t = short_t = p.Profit_for_closing_1_direction
        else:
            mult = ctx.spec.quanto_multiplier * p.Auto_calculated_profit * pv
            long_t = Decimal(long.total_qty or 0) * mult if long.total_qty \
                else Decimal(self.p.base_contracts) * mult
            short_t = Decimal(short.total_qty or 0) * mult if short.total_qty \
                else Decimal(self.p.base_contracts) * mult
        dd = -p.Close_loss_by_drawdown

        if long.profit > dd and short.profit > dd:
            if long.profit >= long_t:
                res.actions.append("close_long_target")
                b.close_direction(s, ctx.bot_id, ctx.symbol, "long", CloseReason.BASKET_TARGET)
                return True
            if short.profit >= short_t:
                res.actions.append("close_short_target")
                b.close_direction(s, ctx.bot_id, ctx.symbol, "short", CloseReason.BASKET_TARGET)
                return True
        else:
            if long.profit + short.profit >= p.Profit_for_closing_2_directions:
                res.actions.append("close_all_combined")
                b.close_all(s, ctx.bot_id, ctx.symbol, CloseReason.COMBINED_TARGET)
                return True

        if long.profit <= -p.Loss_for_closing:
            res.actions.append("close_long_loss")
            b.close_direction(s, ctx.bot_id, ctx.symbol, "long", CloseReason.DIRECTION_STOP_LOSS)
            return True
        if short.profit <= -p.Loss_for_closing:
            res.actions.append("close_short_loss")
            b.close_direction(s, ctx.bot_id, ctx.symbol, "short", CloseReason.DIRECTION_STOP_LOSS)
            return True
        return False

    def _rsi(self, ctx: StrategyContext) -> Decimal | None:
        tf = self.p.Timeframe_indicator
        tf_s = trailing._tf_seconds(tf, self.p.tf_default_s) if tf else self.p.tf_default_s
        candles = ctx.candles(ctx.symbol, tf_s, self.p.RSI_Period + 2)
        return signals.rsi([c.close for c in candles], self.p.RSI_Period)

    def _maybe_place(self, ctx: StrategyContext, st: DirectionState,
                     rsi_value: Decimal | None, hours_ok: bool,
                     pv: Decimal, res: TickResult, blocked: bool) -> None:
        p, s, q = self.p, ctx.session, ctx.quote
        allow = p.Allow_BUY if st.direction == "long" else p.Allow_SELL
        if st.pending is not None or blocked or not allow or not hours_ok:
            return

        ref = q.ask if st.direction == "long" else q.bid
        if st.direction == "long":
            dec = grid.new_long_trigger(p, pv, st, ref, rsi_value)
            ok = dec.place and grid.should_place_long(p, pv, st, dec.trigger)
        else:
            dec = grid.new_short_trigger(p, pv, st, ref, rsi_value)
            ok = dec.place and grid.should_place_short(p, pv, st, dec.trigger)
        if not ok:
            return

        size = sizing.contracts_for_level(p, ctx.spec, st.count)

        # condição da linha 517/537 (D3): (margem_ok && count>0) || EA_makes_first_order
        margin_needed = ctx.spec.margin_initial(dec.trigger, size, ctx.broker.s.leverage)
        margin_ok = margin_needed < ctx.broker.portfolio_state(s, ctx.bot_id).free_margin
        if not (p.EA_makes_first_order or (margin_ok and st.count > 0)):
            res.actions.append(f"place_{st.direction}_skipped_margin")
            return

        idem = f"thanos-{ctx.bot_id}-{ctx.symbol}-{st.direction}-{st.count}-{dec.trigger}"
        ctx.broker.place_stop_entry(
            s, ctx.bot_id, ctx.symbol, st.direction,
            dec.trigger, size, basket_id=st.basket.id if st.basket else None,
            idempotency_key=idem,
        )
        res.actions.append(f"place_{st.direction}@{dec.trigger}x{size}")

    def _maybe_move(self, ctx: StrategyContext, st: DirectionState,
                    pv: Decimal, res: TickResult) -> None:
        if st.pending is None:
            return
        p, q = self.p, ctx.quote
        old = Decimal(str(st.pending.trigger_price))
        if st.direction == "long":
            target = grid.moved_long_target(p, pv, st, q.ask)
            ok = grid.should_move_long(p, pv, st, old, target)
        else:
            target = grid.moved_short_target(p, pv, st, q.bid)
            ok = grid.should_move_short(p, pv, st, old, target)
        if ok and ctx.broker.move_pending(ctx.session, st.pending, target):
            res.actions.append(f"move_{st.direction}:{old}->{target}")
