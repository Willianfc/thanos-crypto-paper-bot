"""Cenários 9–10 do spec §13: fechamento por direção e combinado."""
from __future__ import annotations

from decimal import Decimal

from app.models import BasketStatus, EntryStatus
from tests.conftest import (
    SYM, make_ctx, make_strategy, open_entries, pending_orders, set_quote,
)


def _fill_long(session, bot_id, broker, price: str, qty: int = 1):
    o = broker.place_stop_entry(session, bot_id, SYM, "long", Decimal(price), qty)
    session.commit()
    set_quote(broker.cache, price, str(Decimal(price) + Decimal("0.01")))
    broker.on_tick(session, bot_id, SYM)
    session.commit()


def _fill_short(session, bot_id, broker, price: str, qty: int = 1):
    o = broker.place_stop_entry(session, bot_id, SYM, "short", Decimal(price), qty)
    session.commit()
    set_quote(broker.cache, str(Decimal(price) - Decimal("0.01")), price)
    broker.on_tick(session, bot_id, SYM)
    session.commit()


def test_direction_profit_close(session, bot_id, spec, cache, broker):
    """Cesta long com lucro ≥ alvo fecha todas as longs (+pendente da direção)."""
    _fill_long(session, bot_id, broker, "100.00", qty=4)   # 4 contratos a 100
    assert len(open_entries(session, bot_id, "long")) == 1

    # lucro por contrato = quanto × Δpreço = 0.01 × Δ; alvo fixo 0.05 → Δ=1.25
    strat = make_strategy(Auto_calculated_profit=0, Profit_for_closing_1_direction=Decimal("0.05"))
    set_quote(cache, "101.30", "101.31")    # long lucra 4×0.01×1.30 = 0.052 ≥ 0.05
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker))
    session.commit()
    assert open_entries(session, bot_id, "long") == []


def test_combined_close_not_triggered_below_target(session, bot_id, spec, cache, broker):
    """Modo drawdown ativo, mas combinado abaixo do alvo → nada fecha."""
    _fill_long(session, bot_id, broker, "100.00", qty=2)
    _fill_short(session, bot_id, broker, "100.00", qty=4)

    set_quote(cache, "100.60", "100.61")
    # long +0.012, short −0.024 → combinado −0.012 < 0.01; short < −DD(0.02)
    strat = make_strategy(
        Auto_calculated_profit=0,
        Profit_for_closing_1_direction=Decimal("1"),
        Profit_for_closing_2_directions=Decimal("0.01"),
        Close_loss_by_drawdown=Decimal("0.02"),
    )
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker))
    session.commit()
    assert len(open_entries(session, bot_id, "long")) == 1
    assert len(open_entries(session, bot_id, "short")) == 1


def test_combined_close_positive(session, bot_id, spec, cache, broker):
    """Combinado positivo com uma direção em drawdown fecha tudo."""
    _fill_long(session, bot_id, broker, "100.00", qty=6)
    _fill_short(session, bot_id, broker, "100.00", qty=2)

    # preço sobe 1.0: long +0.06, short −0.02 → combinado +0.04 ≥ 0.03
    # short em drawdown? −0.02 ≤ −DD? DD=0.01 → −0.02 > −0.01... precisa DD menor
    strat = make_strategy(
        Auto_calculated_profit=0,
        Profit_for_closing_1_direction=Decimal("1"),      # não dispara por direção
        Profit_for_closing_2_directions=Decimal("0.03"),
        Close_loss_by_drawdown=Decimal("0.015"),          # short −0.02 ≤ −0.015 → modo comb
    )
    set_quote(cache, "101.00", "101.01")
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker))
    session.commit()
    assert open_entries(session, bot_id, "long") == []
    assert open_entries(session, bot_id, "short") == []
    assert pending_orders(session, bot_id) == []


def test_direction_loss_close(session, bot_id, spec, cache, broker):
    """Loss_for_closing: perda da direção fecha só aquela direção."""
    _fill_long(session, bot_id, broker, "100.00", qty=4)
    _fill_short(session, bot_id, broker, "100.00", qty=4)

    strat = make_strategy(
        Auto_calculated_profit=0,
        Profit_for_closing_1_direction=Decimal("999"),
        Loss_for_closing=Decimal("0.03"),
        Close_loss_by_drawdown=Decimal("0.001"),
    )
    set_quote(cache, "99.00", "99.01")   # long −0.04 ≤ −0.03 → fecha long; short lucra
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker))
    session.commit()
    assert open_entries(session, bot_id, "long") == []
    assert len(open_entries(session, bot_id, "short")) == 1


def test_max_allowed_loss_blocks_direction(session, bot_id, spec, cache, broker):
    """Maximum_allowed_loss bloqueia novas pendentes da direção sem fechar."""
    _fill_long(session, bot_id, broker, "100.00", qty=4)
    strat = make_strategy(Maximum_allowed_loss=Decimal("0.03"))
    set_quote(cache, "98.00", "98.01")   # long −0.08 ≤ −0.03 → bloqueado
    ctx = make_ctx(session, bot_id, spec, cache, broker)
    strat.on_tick(ctx)
    session.commit()
    assert len(open_entries(session, bot_id, "long")) == 1      # não fechou
    assert pending_orders(session, bot_id, "long") == []        # não arma nova
