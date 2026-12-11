"""Cenários 11–12 do spec §13: trailing individual corrigido (spec §4)."""
from __future__ import annotations

from decimal import Decimal

from app.models import EntryStatus
from tests.conftest import (
    SYM, make_ctx, make_candles, make_strategy, open_entries,
    set_quote,
)


def _fill(session, bot_id, broker, direction, price: str, qty=1):
    p = Decimal(price)
    broker.place_stop_entry(session, bot_id, SYM, direction, p, qty)
    session.commit()
    if direction == "long":
        set_quote(broker.cache, str(p), str(p + Decimal("0.01")))
    else:
        set_quote(broker.cache, str(p - Decimal("0.01")), str(p))
    broker.on_tick(session, bot_id, SYM)
    session.commit()


def test_corrected_trailing_closes_only_hit_entry(session, bot_id, spec, cache, broker):
    """Spec §4: SL de UMA entrada atinge → fecha só ela; a outra segue aberta."""
    _fill(session, bot_id, broker, "long", "100.00")
    _fill(session, bot_id, broker, "long", "100.40")

    candles = make_candles(["100.00"] * 10)
    candles[-1].low = Decimal("100.30")      # candidato de SL
    strat = make_strategy(trailing_mode="corrected", Trailing_type=1,
                          Minimum_trailing_profit=Decimal("10"),
                          Auto_calculated_profit=0,
                          Profit_for_closing_1_direction=Decimal("999"))
    set_quote(cache, "100.45", "100.46")
    # e1 (100.00): lucro 0.45 ≥ 10pts → SL arma; e2 (100.40): lucro 0.05 → sem SL
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker, candles))
    session.commit()

    e1, e2 = open_entries(session, bot_id, "long")
    assert Decimal(str(e1.stop_loss)) == Decimal("100.30")
    assert e2.stop_loss is None

    # bid toca o SL de e1 → só e1 fecha; e2 permanece aberta
    set_quote(cache, "100.29", "100.30")
    broker.on_tick(session, bot_id, SYM)
    session.commit()
    remaining = open_entries(session, bot_id, "long")
    assert len(remaining) == 1 and remaining[0].id == e2.id
    assert e1.status == EntryStatus.CLOSED.value
    assert e1.close_reason == "individual_stop"


def test_corrected_trailing_protects_unprofited_entry(session, bot_id, spec, cache, broker):
    """Entrada sem lucro mínimo NÃO recebe trailing (corrige D2/D10)."""
    _fill(session, bot_id, broker, "long", "100.00")
    _fill(session, bot_id, broker, "long", "100.40")

    candles = make_candles(["100.00"] * 10)
    candles[-1].low = Decimal("100.35")      # SL candidato acima da 2ª entrada!
    strat = make_strategy(trailing_mode="corrected", Trailing_type=1,
                          Minimum_trailing_profit=Decimal("10"),
                          Auto_calculated_profit=0,
                          Profit_for_closing_1_direction=Decimal("999"))
    set_quote(cache, "100.45", "100.46")
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker, candles))
    session.commit()

    e1, e2 = open_entries(session, bot_id, "long")
    assert e1.stop_loss is not None          # entrada 1 tem +0.45 lucro → traila
    # entrada 2 (100.40) tem só +0.05 < 10pts → sem SL de trailing
    assert e2.stop_loss is None or Decimal(str(e2.stop_loss)) < Decimal("100.35")


def test_trailing_ratchet_never_widens(session, bot_id, spec, cache, broker):
    """SL nunca recua: candidato inferior ao SL atual é ignorado."""
    _fill(session, bot_id, broker, "long", "100.00")
    candles = make_candles(["101.00"] * 10)
    candles[-1].low = Decimal("100.80")
    strat = make_strategy(trailing_mode="corrected", Trailing_type=1,
                          Auto_calculated_profit=0,
                          Profit_for_closing_1_direction=Decimal("999"))
    set_quote(cache, "101.00", "101.01")
    ctx = make_ctx(session, bot_id, spec, cache, broker, candles)
    strat.on_tick(ctx); session.commit()
    e = open_entries(session, bot_id, "long")[0]
    sl1 = Decimal(str(e.stop_loss))
    assert sl1 == Decimal("100.80")

    candles2 = make_candles(["100.50"] * 10)
    candles2[-1].low = Decimal("100.60")     # candidato mais baixo → ignorar
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker, candles2))
    session.commit()
    assert Decimal(str(e.stop_loss)) == sl1


def test_trailing_history_recorded(session, bot_id, spec, cache, broker):
    from sqlalchemy import select
    from app.models import EntryStopHistory
    _fill(session, bot_id, broker, "long", "100.00")
    candles = make_candles(["101.00"] * 10)
    candles[-1].low = Decimal("100.80")
    strat = make_strategy(trailing_mode="corrected", Trailing_type=1,
                          Auto_calculated_profit=0,
                          Profit_for_closing_1_direction=Decimal("999"))
    set_quote(cache, "101.00", "101.01")
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker, candles))
    session.commit()
    hist = session.execute(select(EntryStopHistory)).scalars().all()
    assert len(hist) == 1
    assert hist[0].reason == "trailing_corrected"
    assert hist[0].new_sl is not None


def test_trailing_off_by_default(session, bot_id, spec, cache, broker):
    """Spec §4: trailing desabilitado por padrão no modo compatibilidade."""
    _fill(session, bot_id, broker, "long", "100.00")
    strat = make_strategy(Auto_calculated_profit=0,
                          Profit_for_closing_1_direction=Decimal("999"))   # trailing_mode="off"
    set_quote(cache, "101.00", "101.01")
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker,
                           make_candles(["100.80"] * 10)))
    session.commit()
    assert open_entries(session, bot_id, "long")[0].stop_loss is None
