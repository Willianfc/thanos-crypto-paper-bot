"""Carteira virtual — balance, equity, margem, exposição, liquidação.

Margem isolada por entrada (cada Entry carrega `margin_allocated`).
Equity = balance + Σ PnL flutuante (marcado no lado conservador do spread:
longs marcam no Bid, shorts no Ask).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.exchange.contracts import ContractSpec
from app.exchange.market_data import MarketDataCache
from app.models import Entry, EntryStatus

DIR_SIGN = {"long": 1, "short": -1}


def mark_price_for_close(direction: str, bid: Decimal, ask: Decimal) -> Decimal:
    """Preço de marcação para fechamento/margem — lado conservador do spread."""
    return bid if direction == "long" else ask


@dataclass
class PortfolioState:
    balance: Decimal
    equity: Decimal
    unrealized_pnl: Decimal
    margin_used: Decimal
    free_margin: Decimal
    exposure: Decimal            # nocional total aberto
    open_assets: set[str] = field(default_factory=set)


def open_entries(session: Session, bot_id: int, symbol: str | None = None) -> list[Entry]:
    q = select(Entry).where(Entry.bot_id == bot_id, Entry.status == EntryStatus.OPEN.value)
    if symbol:
        q = q.where(Entry.symbol == symbol)
    return list(session.execute(q).scalars())


def compute_state(
    session: Session,
    bot_id: int,
    specs: dict[str, ContractSpec],
    cache: MarketDataCache,
    balance: Decimal,
) -> PortfolioState:
    unreal = Decimal(0)
    margin = Decimal(0)
    exposure = Decimal(0)
    assets: set[str] = set()
    for e in open_entries(session, bot_id):
        spec = specs.get(e.symbol)
        q = cache.get(e.symbol)
        if spec is None or q is None:
            continue
        mark = mark_price_for_close(e.direction, q.bid, q.ask)
        unreal += spec.pnl(DIR_SIGN[e.direction], Decimal(str(e.entry_price)), mark, e.qty_remaining)
        margin += Decimal(str(e.margin_allocated))
        exposure += spec.notional(mark, e.qty_remaining)
        assets.add(e.symbol)
    equity = balance + unreal
    return PortfolioState(
        balance=balance,
        equity=equity,
        unrealized_pnl=unreal,
        margin_used=margin,
        free_margin=equity - margin,
        exposure=exposure,
        open_assets=assets,
    )


def liquidation_triggered(entry: Entry, spec: ContractSpec, bid: Decimal, ask: Decimal) -> bool:
    """Liquidação simplificada de margem isolada:

    liquida quando a perda flutuante consome a margem alocada menos a margem
    de manutenção estimada (notional × maint_margin_rate).
    """
    mark = mark_price_for_close(entry.direction, bid, ask)
    pnl = spec.pnl(DIR_SIGN[entry.direction], Decimal(str(entry.entry_price)), mark, entry.qty_remaining)
    maint = spec.notional(mark, entry.qty_remaining) * spec.maint_margin_rate
    return pnl <= -(Decimal(str(entry.margin_allocated)) - maint)
