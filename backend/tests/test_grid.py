"""Cenários 1–7 do spec §13: pendentes, entradas, progressão, distância, move."""
from __future__ import annotations

from decimal import Decimal

from tests.conftest import (
    SYM, make_ctx, make_candles, make_strategy, open_entries,
    pending_orders, set_quote,
)


def test_first_buystop_and_sellstop(session, bot_id, spec, cache, broker):
    """Sem posições: BUYSTOP a ask+First_step e SELLSTOP a bid−First_step."""
    set_quote(cache, "100.00", "100.01")
    strat = make_strategy()
    ctx = make_ctx(session, bot_id, spec, cache, broker)
    strat.on_tick(ctx)
    session.commit()

    long_p, short_p = pending_orders(session, bot_id, "long"), pending_orders(session, bot_id, "short")
    assert len(long_p) == 1 and len(short_p) == 1
    assert Decimal(str(long_p[0].trigger_price)) == Decimal("100.11")   # 100.01 + 10×0.01
    assert Decimal(str(short_p[0].trigger_price)) == Decimal("99.90")   # 100.00 − 10×0.01
    assert long_p[0].size_contracts == 1


def test_buystop_fills_on_ask_cross(session, bot_id, spec, cache, broker):
    set_quote(cache, "100.00", "100.01")
    strat = make_strategy()
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker))
    session.commit()

    set_quote(cache, "100.11", "100.12")     # ask cruza o trigger 100.11
    broker.on_tick(session, bot_id, SYM)
    session.commit()
    entries = open_entries(session, bot_id, "long")
    assert len(entries) == 1
    assert Decimal(str(entries[0].entry_price)) == Decimal("100.12")


def test_sellstop_fills_on_bid_cross(session, bot_id, spec, cache, broker):
    set_quote(cache, "100.00", "100.01")
    strat = make_strategy()
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker))
    session.commit()

    set_quote(cache, "99.89", "99.90")       # bid cruza o trigger 99.90
    broker.on_tick(session, bot_id, SYM)
    session.commit()
    entries = open_entries(session, bot_id, "short")
    assert len(entries) == 1
    assert Decimal(str(entries[0].entry_price)) == Decimal("99.89")


def test_no_new_pending_below_grid_until_spacing(session, bot_id, spec, cache, broker):
    """Após fill, nova pendente só aparece quando o preço cai abaixo da grade."""
    set_quote(cache, "100.00", "100.01")
    strat = make_strategy()
    ctx = make_ctx(session, bot_id, spec, cache, broker)
    strat.on_tick(ctx); session.commit()
    set_quote(cache, "100.11", "100.12")
    broker.on_tick(session, bot_id, SYM); session.commit()

    # preço lateral: alvo ask+0.30=100.42 não é ≤ min(100.12)−0.30 → sem pendente
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker))
    session.commit()
    assert pending_orders(session, bot_id, "long") == []

    # preço cai: ask=99.50 → alvo 99.80 ≤ 99.82 → pendente armada
    set_quote(cache, "99.49", "99.50")
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker))
    session.commit()
    p = pending_orders(session, bot_id, "long")
    assert len(p) == 1
    assert Decimal(str(p[0].trigger_price)) == Decimal("99.80")
    assert p[0].size_contracts == 2            # round(1.5^1)


def test_pending_chases_price_down(session, bot_id, spec, cache, broker):
    """Pendente reposiciona seguindo o preço (Move_step de histerese)."""
    set_quote(cache, "99.49", "99.50")
    strat = make_strategy()
    # cria entrada manual em 100.12 para simular grade existente
    o = broker.place_stop_entry(session, bot_id, SYM, "long", Decimal("100.12"), 1)
    session.commit()
    set_quote(cache, "100.11", "100.12")
    broker.on_tick(session, bot_id, SYM); session.commit()

    set_quote(cache, "99.49", "99.50")
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker))
    session.commit()
    p = pending_orders(session, bot_id, "long")[0]
    assert Decimal(str(p.trigger_price)) == Decimal("99.80")

    # queda adicional: alvo passa a 99.30 — pendente persegue
    set_quote(cache, "98.99", "99.00")
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker))
    session.commit()
    assert Decimal(str(p.trigger_price)) == Decimal("99.30")

    # queda adicional: abaixo do fundo da grade a pendente persegue a cada tick
    # (cláusula `target <= min − dist` do original dispara mesmo < Move_step —
    #  histerese só opera fora dessa faixa; ver análise §6)
    set_quote(cache, "98.96", "98.97")
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker))
    session.commit()
    assert Decimal(str(p.trigger_price)) == Decimal("99.27")


def test_progression_sizes(session, bot_id, spec, cache, broker):
    """Tamanhos: 1, 2, 2, 3, 5 para mult=1.5 (round half-up)."""
    from app.strategies.thanos.sizing import contracts_for_level
    strat = make_strategy()
    sizes = [contracts_for_level(strat.p, spec, n) for n in range(5)]
    assert sizes == [1, 2, 2, 3, 5]


def test_only_one_pending_per_direction(session, bot_id, spec, cache, broker):
    set_quote(cache, "100.00", "100.01")
    strat = make_strategy()
    ctx = make_ctx(session, bot_id, spec, cache, broker)
    strat.on_tick(ctx)
    strat.on_tick(ctx)   # tick repetido não duplica
    session.commit()
    assert len(pending_orders(session, bot_id, "long")) == 1
    assert len(pending_orders(session, bot_id, "short")) == 1
