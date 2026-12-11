"""Estado da cesta por direção — equivalente ao bloco de agregação do start()
(linhas 364–430 do original)."""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.exchange.contracts import ContractSpec
from app.exchange.market_data import Quote
from app.execution.portfolio import DIR_SIGN, mark_price_for_close
from app.models import Basket, BasketStatus, Entry, EntryStatus, Order, OrderStatus


@dataclass
class DirectionState:
    """Espelha Li_80/Ld_16/price_108/price_116 (+pendente) para uma direção."""
    direction: str
    count: int = 0                       # Li_80 / Li_84
    total_qty: int = 0                   # Ld_24 / Ld_32 (em contratos)
    profit: Decimal = Decimal(0)         # Ld_16 / Ld_8 (flutuante, USDT)
    min_price: Decimal | None = None     # price_116 / price_132 (entradas)
    max_price: Decimal | None = None     # price_124 (entradas, p/ sell)
    extreme_incl_pending: Decimal | None = None  # price_108 / price_132 c/ pendente
    avg_price: Decimal | None = None     # price_172 / price_180
    pending: Order | None = None         # ticket_100 / ticket_104
    basket: Basket | None = None
    entries: list[Entry] = field(default_factory=list)


def direction_state(
    session: Session,
    bot_id: int,
    symbol: str,
    direction: str,          # "long" | "short"
    spec: ContractSpec,
    quote: Quote,
) -> DirectionState:
    st = DirectionState(direction=direction)
    basket = session.execute(
        select(Basket).where(
            Basket.bot_id == bot_id,
            Basket.symbol == symbol,
            Basket.direction == direction,
            Basket.status == BasketStatus.OPEN.value,
        )
    ).scalar_one_or_none()
    st.basket = basket

    entries = session.execute(
        select(Entry).where(
            Entry.bot_id == bot_id,
            Entry.symbol == symbol,
            Entry.direction == direction,
            Entry.status == EntryStatus.OPEN.value,
        ).order_by(Entry.id)
    ).scalars()

    weighted = Decimal(0)
    for e in entries:
        price = Decimal(str(e.entry_price))
        st.count += 1
        st.total_qty += e.qty_remaining
        weighted += price * e.qty_remaining
        st.profit += spec.pnl(DIR_SIGN[direction], price,
                              mark_price_for_close(direction, quote.bid, quote.ask),
                              e.qty_remaining)
        if st.min_price is None or price < st.min_price:
            st.min_price = price
        if st.max_price is None or price > st.max_price:
            st.max_price = price
        st.entries.append(e)

    if st.total_qty > 0:
        st.avg_price = weighted / st.total_qty

    pending = session.execute(
        select(Order).where(
            Order.bot_id == bot_id,
            Order.symbol == symbol,
            Order.side == direction,
            Order.status == OrderStatus.PENDING.value,
        ).order_by(Order.id)
    ).scalars().first()
    st.pending = pending

    # price_108 (buy): máxima entre entradas E pendente; price_132 (sell): mínima
    if direction == "long":
        st.extreme_incl_pending = st.max_price
        if pending and (st.extreme_incl_pending is None
                        or Decimal(str(pending.trigger_price)) > st.extreme_incl_pending):
            st.extreme_incl_pending = Decimal(str(pending.trigger_price))
    else:
        st.extreme_incl_pending = st.min_price
        if pending and (st.extreme_incl_pending is None
                        or Decimal(str(pending.trigger_price)) < st.extreme_incl_pending):
            st.extreme_incl_pending = Decimal(str(pending.trigger_price))
    return st
