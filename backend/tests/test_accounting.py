"""Cenários 20–23 do spec §13: taxas, funding, drawdown, long+short."""
from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, select

from app.core.config import Settings
from app.exchange.market_data import MarketDataCache
from app.execution import accounting
from app.execution.paper_broker import PaperBroker
from app.execution.risk_manager import RiskManager
from app.models import Entry, EntryStatus, Ledger
from tests.conftest import SYM, open_entries, set_quote


def _fee_settings(settings: Settings) -> Settings:
    s = settings.model_copy()
    s.taker_fee_rate = Decimal("0.001")
    return s


def test_fees_on_open_and_close(session, bot_id, spec, settings):
    cache = MarketDataCache(stale_ms=60000)
    s = _fee_settings(settings)
    brk = PaperBroker({SYM: spec}, cache, RiskManager(s), s)
    brk.place_stop_entry(session, bot_id, SYM, "long", Decimal("100.00"), 1)
    session.commit()
    set_quote(cache, "100.00", "100.01")
    brk.on_tick(session, bot_id, SYM)
    session.commit()

    e = open_entries(session, bot_id, "long")[0]
    brk.close_entry(session, e, Decimal("101.00"), "manual")
    session.commit()

    fees = session.execute(
        select(Ledger).where(Ledger.kind == "fee")
    ).scalars().all()
    assert len(fees) == 2   # abertura + fechamento
    # notional abertura ≈ 1.0001 → fee 0.001; notional fechamento 1.01 → 0.00101
    total_fees = sum(Decimal(str(f.amount)) for f in fees)
    assert total_fees == Decimal("0") - (Decimal("1.0001") * Decimal("0.001")
                                         + Decimal("1.01") * Decimal("0.001"))


def test_funding_accounting(session, bot_id, spec, cache, broker):
    """Funding debita longs/credita shorts conforme sinal da taxa."""
    broker.place_stop_entry(session, bot_id, SYM, "long", Decimal("100.00"), 1)
    session.commit()
    set_quote(cache, "100.00", "100.01")
    broker.on_tick(session, bot_id, SYM)
    session.commit()

    rate = Decimal("0.0001")
    total = Decimal(0)
    for e in open_entries(session, bot_id):
        mark = Decimal("100.005")
        notional = spec.notional(mark, e.qty_remaining)
        sign = 1 if e.direction == "long" else -1
        total += -rate * notional * sign
    row = accounting.record(session, bot_id, "funding", total, ref_id=SYM)
    session.commit()
    assert row.amount < 0     # longs pagam com funding positivo
    # e o funding aparece no ledger — não no realized pnl das entradas
    assert all(e.realized_pnl == 0 for e in open_entries(session, bot_id))


def test_drawdown_tracking(session, bot_id, spec, cache, broker, settings):
    """Drawdown = pico de equity − equity atual (spec §13.22)."""
    from app.execution.portfolio import compute_state
    risk = broker.risk
    set_quote(cache, "100.00", "100.01")
    st = compute_state(session, bot_id, spec_map(broker), cache, Decimal("100"))
    assert risk.current_drawdown(bot_id, st.equity) == 0
    # equity cai para 90 → dd 10
    dd = risk.current_drawdown(bot_id, Decimal("90"))
    assert dd == Decimal("10")
    # recupera parcial → dd reduz
    assert risk.current_drawdown(bot_id, Decimal("95")) == Decimal("5")
    # novo pico → dd 0
    assert risk.current_drawdown(bot_id, Decimal("101")) == 0


def spec_map(broker):
    return broker.specs


def test_long_short_simultaneous(session, bot_id, spec, cache, broker):
    """Long e Short abertos simultaneamente na simulação (spec §13.23)."""
    broker.place_stop_entry(session, bot_id, SYM, "long", Decimal("100.00"), 1)
    broker.place_stop_entry(session, bot_id, SYM, "short", Decimal("99.50"), 1)
    session.commit()
    set_quote(cache, "100.00", "100.01")
    broker.on_tick(session, bot_id, SYM)
    session.commit()
    set_quote(cache, "99.49", "99.50")
    broker.on_tick(session, bot_id, SYM)
    session.commit()
    assert len(open_entries(session, bot_id, "long")) == 1
    assert len(open_entries(session, bot_id, "short")) == 1
