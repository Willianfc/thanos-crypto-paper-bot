"""Cenários 13–15 do spec §13: margem, exposição, perda diária."""
from __future__ import annotations

from decimal import Decimal

from app.models import OrderStatus
from app.execution import accounting
from app.models import LedgerKind
from tests.conftest import (
    SYM, make_ctx, make_strategy, open_entries, pending_orders, set_quote,
)


def test_margin_reject_on_fill(session, bot_id, spec, cache, broker):
    """Ordem que estoura margem por ativo é rejeitada com motivo registrado."""
    # pendente gigante: 50 contratos → margem 25 > max_por_ativo 20
    o = broker.place_stop_entry(session, bot_id, SYM, "long", Decimal("100.00"), 50)
    session.commit()
    set_quote(cache, "100.00", "100.01")
    broker.on_tick(session, bot_id, SYM)
    session.commit()
    assert o.status == OrderStatus.REJECTED.value
    assert "margem" in (o.reject_reason or "")
    assert open_entries(session, bot_id) == []


def test_max_simultaneous_assets(session, bot_id, spec, cache, broker, settings):
    """Máx. de ativos: entrada em 4º símbolo rejeitada."""
    from app.exchange.contracts import ContractSpec
    specs = {f"S{i}_USDT": ContractSpec(
        symbol=f"S{i}_USDT", underlying=f"S{i}", tick_size=Decimal("0.01"),
        quanto_multiplier=Decimal("0.01"), order_size_min=1, order_size_max=None,
        leverage_max=100, maint_margin_rate=Decimal("0.005"),
        funding_interval_s=28800, tradeable=True, enable_trading=True,
    ) for i in range(4)}
    brk = __import__("app.execution.paper_broker", fromlist=["PaperBroker"]).PaperBroker(
        specs, cache, broker.risk, settings)
    for i in range(3):
        sym = f"S{i}_USDT"
        cache.update(sym, Decimal("100.00"), Decimal("100.01"))
        o = brk.place_stop_entry(session, bot_id, sym, "long", Decimal("100.00"), 1)
        session.commit()
        brk.on_tick(session, bot_id, sym)
        session.commit()
    # 4º ativo
    cache.update("S3_USDT", Decimal("100.00"), Decimal("100.01"))
    o4 = brk.place_stop_entry(session, bot_id, "S3_USDT", "long", Decimal("100.00"), 1)
    session.commit()
    brk.on_tick(session, bot_id, "S3_USDT")
    session.commit()
    assert o4.status == OrderStatus.REJECTED.value
    assert "simultâneos" in (o4.reject_reason or "")


def test_daily_loss_limit_blocks_entries(session, bot_id, spec, cache, broker, settings):
    """Perda diária ≥ limite → novas entradas rejeitadas até o próximo dia."""
    accounting.record(session, bot_id, LedgerKind.REALIZED_PNL, Decimal("-3.50"),
                      note="perda simulada")
    session.commit()
    o = broker.place_stop_entry(session, bot_id, SYM, "long", Decimal("100.00"), 1)
    session.commit()
    set_quote(cache, "100.00", "100.01")
    broker.on_tick(session, bot_id, SYM)
    session.commit()
    assert o.status == OrderStatus.REJECTED.value
    assert "diária" in (o.reject_reason or "")


def test_min_size_reject(session, bot_id, spec, cache, broker):
    o = broker.place_stop_entry(session, bot_id, SYM, "long", Decimal("100.00"), 0)
    session.commit()
    set_quote(cache, "100.00", "100.01")
    broker.on_tick(session, bot_id, SYM)
    session.commit()
    assert o.status == OrderStatus.REJECTED.value
