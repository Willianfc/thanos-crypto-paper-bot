"""Cenários 16–19 + 25 do spec §13: reinício, recuperação, dados stale,
desconexão, idempotência."""
from __future__ import annotations

from decimal import Decimal

from app.exchange.contracts import ConversionPolicy
from app.execution.paper_broker import PaperBroker
from app.execution.risk_manager import RiskManager
from app.models import OrderStatus
from app.strategies.thanos.config import ThanosParams
from app.strategies.thanos.strategy import ThanosStrategy
from tests.conftest import (
    SYM, make_ctx, make_strategy, open_entries, pending_orders, set_quote,
)


def test_restart_recovers_state(session, bot_id, spec, cache, broker, settings):
    """Após 'reinício' (novos objetos), entradas e pendentes persistem e operam."""
    set_quote(cache, "100.00", "100.01")
    strat = make_strategy()
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker))
    session.commit()
    assert len(pending_orders(session, bot_id)) == 2

    # simula restart: novos broker/strategy sobre o MESMO banco
    broker2 = PaperBroker({SYM: spec}, cache, RiskManager(settings), settings)
    strat2 = ThanosStrategy(ThanosParams(), ConversionPolicy())
    ctx = make_ctx(session, bot_id, spec, cache, broker2)
    strat2.on_tick(ctx)
    session.commit()
    # não duplica pendentes — estado veio do banco
    assert len(pending_orders(session, bot_id)) == 2

    # pendente do "antes do restart" ainda dispara
    set_quote(cache, "100.11", "100.12")
    broker2.on_tick(session, bot_id, SYM)
    session.commit()
    assert len(open_entries(session, bot_id, "long")) == 1


def test_stale_data_blocks_execution(session, bot_id, spec, cache, broker):
    """Dado desatualizado: nenhum trigger executa (spec §8)."""
    cache.stale_ms = 50
    set_quote(cache, "100.00", "100.01")
    o = broker.place_stop_entry(session, bot_id, SYM, "long", Decimal("100.00"), 1)
    session.commit()
    set_quote(cache, "100.50", "100.51")     # cruzaria, mas está stale
    cache.quotes[SYM].ts_ms -= 60000         # quote de 1 min atrás
    broker.on_tick(session, bot_id, SYM)
    session.commit()
    assert o.status == OrderStatus.PENDING.value
    assert open_entries(session, bot_id) == []


def test_idempotent_order_key(session, bot_id, spec, cache, broker):
    """Mesma idempotency_key → uma única ordem (spec §8)."""
    k = "dup-key-1"
    o1 = broker.place_stop_entry(session, bot_id, SYM, "long", Decimal("100.00"), 1,
                                 idempotency_key=k)
    session.commit()
    o2 = broker.place_stop_entry(session, bot_id, SYM, "long", Decimal("100.00"), 1,
                                 idempotency_key=k)
    session.commit()
    assert o1.id == o2.id
    assert len(pending_orders(session, bot_id, "long")) == 1


def test_no_double_close(session, bot_id, spec, cache, broker):
    """Fechar cesta 2× é no-op — sem PnL duplicado (spec §8/§4)."""
    from app.models import Basket, CloseReason
    from sqlalchemy import select
    broker.place_stop_entry(session, bot_id, SYM, "long", Decimal("100.00"), 1)
    session.commit()
    set_quote(cache, "100.00", "100.01")
    broker.on_tick(session, bot_id, SYM)
    session.commit()

    basket = session.execute(
        select(Basket).where(Basket.status == "open")
    ).scalar_one()
    broker.close_basket(session, basket, CloseReason.BASKET_TARGET)
    session.commit()
    broker.close_basket(session, basket, CloseReason.BASKET_TARGET)  # 2ª vez: no-op
    session.commit()
    from app.models import Ledger
    realized = session.execute(
        select(Ledger).where(Ledger.kind == "realized_pnl")
    ).scalars().all()
    assert len(realized) == 1


def test_position_never_without_ledger(session, bot_id, spec, cache, broker):
    """Toda abertura/fechamento gera linhas de ledger (integridade spec §8)."""
    broker.place_stop_entry(session, bot_id, SYM, "long", Decimal("100.00"), 1)
    session.commit()
    set_quote(cache, "100.00", "100.01")
    broker.on_tick(session, bot_id, SYM)
    session.commit()
    from sqlalchemy import func, select
    from app.models import Entry, Ledger
    entries = session.execute(select(func.count()).select_from(Entry)).scalar_one()
    ledgers = session.execute(select(func.count()).select_from(Ledger)).scalar_one()
    assert entries == 1 and ledgers >= 2   # depósito + fee de abertura
