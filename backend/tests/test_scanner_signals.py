"""Cenários 8 e 24 do spec §13: RSI on/off e scanner com inelegíveis."""
from __future__ import annotations

from decimal import Decimal

from app.models import MarketTick
from app.scanner.scanner import ScannerConfig, evaluate_symbol
from app.strategies.thanos.signals import rsi, trading_hours_ok
from tests.conftest import (
    SYM, make_ctx, make_candles, make_strategy, pending_orders, set_quote,
)


# ---------- RSI / horário ----------

def test_rsi_gate_blocks_first_buy(session, bot_id, spec, cache, broker):
    """RSI alto (>oversold) bloqueia 1ª compra quando indicadores ativos."""
    strat = make_strategy(Opening_1_order_on_indicators=True)
    candles = make_candles([str(100 + i) for i in range(10)])   # só subindo → RSI 100
    set_quote(cache, "100.00", "100.01")
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker, candles))
    session.commit()
    assert pending_orders(session, bot_id, "long") == []        # RSI 100 ≥ 15 → sem buy


def test_rsi_gate_allows_first_buy(session, bot_id, spec, cache, broker):
    """RSI < oversold libera 1ª compra."""
    strat = make_strategy(Opening_1_order_on_indicators=True)
    candles = make_candles([str(100 - i) for i in range(10)])   # só caindo → RSI 0
    set_quote(cache, "100.00", "100.01")
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker, candles))
    session.commit()
    assert len(pending_orders(session, bot_id, "long")) == 1


def test_rsi_disabled_default(session, bot_id, spec, cache, broker):
    """Default Opening_1_order_on_indicators=False → 1ª ordem incondicional."""
    strat = make_strategy()
    candles = make_candles([str(100 + i) for i in range(10)])
    set_quote(cache, "100.00", "100.01")
    strat.on_tick(make_ctx(session, bot_id, spec, cache, broker, candles))
    session.commit()
    assert len(pending_orders(session, bot_id, "long")) == 1


def test_trading_hours():
    assert trading_hours_ok(12, 0, 24)
    assert not trading_hours_ok(12, 8, 11)
    assert trading_hours_ok(2, 22, 6)      # janela cruzando meia-noite
    assert not trading_hours_ok(12, 22, 6)


def test_rsi_function():
    up = [Decimal(str(100 + i)) for i in range(10)]
    assert rsi(up, 5) == Decimal(100)
    down = [Decimal(str(100 - i)) for i in range(10)]
    assert rsi(down, 5) == Decimal(0)
    assert rsi([Decimal("1")], 5) is None


# ---------- Scanner ----------

def test_scanner_rejects_ineligible(session, bot_id, spec, cache, settings):
    cfg = ScannerConfig(min_volume_24h=Decimal("1000"))
    # sem quote → stale
    ev = evaluate_symbol("NOPE_USDT", None, cache, None, [], cfg, settings)
    assert not ev.eligible and "contrato_desconhecido" in ev.reasons

    # contrato não negociável
    spec2 = spec.__class__(**{**spec.__dict__, "enable_trading": False})
    cache.update(SYM, Decimal("100"), Decimal("100.05"))
    ev = evaluate_symbol(SYM, spec2, cache, None, [], cfg, settings)
    assert not ev.eligible and "trading_desabilitado" in ev.reasons

    # spread alto
    cache.update(SYM, Decimal("100"), Decimal("100.50"))
    tick = MarketTick(symbol=SYM, bid=Decimal("100"), ask=Decimal("100.50"),
                      volume_24h=Decimal("9999999"))
    candles = make_candles(["100"] * 50)
    ev = evaluate_symbol(SYM, spec, cache, tick, candles, cfg, settings)
    assert not ev.eligible
    assert any(r and r.startswith("spread_alto") for r in ev.reasons)


def test_scanner_accepts_good_asset(session, bot_id, spec, cache, settings):
    cfg = ScannerConfig(min_volume_24h=Decimal("1000"), vol_min_pct=Decimal("0.1"))
    cache.update(SYM, Decimal("100.00"), Decimal("100.02"))
    tick = MarketTick(symbol=SYM, bid=Decimal("100"), ask=Decimal("100.02"),
                      volume_24h=Decimal("5000000"),
                      funding_rate=Decimal("0.0001"))
    candles = make_candles(
        [str(Decimal("100") + (Decimal(i) % 5) / 10) for i in range(96)])
    ev = evaluate_symbol(SYM, spec, cache, tick, candles, cfg, settings)
    assert ev.eligible, ev.reasons
    assert Decimal(0) <= ev.score <= Decimal(100)
