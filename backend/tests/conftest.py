"""Fixtures determinísticas — sqlite em memória, preços sintéticos."""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.database.base import Base
from app.exchange.contracts import ContractSpec, ConversionPolicy
from app.exchange.market_data import MarketDataCache
from app.execution.paper_broker import PaperBroker
from app.execution.risk_manager import RiskManager
from app.execution import accounting
from app.models import Bot, BotStatus, LedgerKind
from app.strategies.thanos.config import ThanosParams
from app.strategies.thanos import trailing as trailing_mod
from app.strategies.thanos.strategy import StrategyContext, ThanosStrategy

SYM = "TEST_USDT"


@pytest.fixture
def settings() -> Settings:
    return Settings(
        trading_mode="PAPER",
        enable_live_trading=False,
        initial_virtual_balance=Decimal("100"),
        leverage=2,
        risk_max_committed_margin=Decimal("60"),
        risk_margin_reserve=Decimal("40"),
        risk_max_margin_per_asset=Decimal("20"),
        risk_max_simultaneous_assets=3,
        risk_daily_loss_limit=Decimal("3"),
        risk_drawdown_limit=Decimal("15"),
        maker_fee_rate=Decimal("0"),
        taker_fee_rate=Decimal("0"),
        slippage_ticks=Decimal("0"),
        market_data_stale_ms=60000,
    )


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    s = sessionmaker(bind=engine, expire_on_commit=False)()
    yield s
    s.close()


@pytest.fixture
def spec() -> ContractSpec:
    # notional ≈ 1 USDT/contrato a preço 100 → margem 0.5 @2x
    return ContractSpec(
        symbol=SYM, underlying="TEST",
        tick_size=Decimal("0.01"), quanto_multiplier=Decimal("0.01"),
        order_size_min=1, order_size_max=None, leverage_max=100,
        maint_margin_rate=Decimal("0.005"), funding_interval_s=28800,
        tradeable=True, enable_trading=True,
    )


@pytest.fixture
def bot_id(session) -> int:
    bot = Bot(name="thanos-test", strategy_type="thanos", status=BotStatus.RUNNING.value)
    session.add(bot)
    session.flush()
    accounting.record(session, bot.id, LedgerKind.DEPOSIT, Decimal("100"),
                      note="saldo inicial teste")
    session.commit()
    return bot.id


@pytest.fixture
def cache() -> MarketDataCache:
    return MarketDataCache(stale_ms=60000)


@pytest.fixture
def broker(spec, cache, settings) -> PaperBroker:
    return PaperBroker({SYM: spec}, cache, RiskManager(settings), settings)


def set_quote(cache: MarketDataCache, bid: str, ask: str, last: str | None = None) -> None:
    cache.update(SYM, Decimal(bid), Decimal(ask),
                 Decimal(last) if last else None)


def make_candles(closes: list[str], spread: str = "0.05") -> list[trailing_mod.Candle]:
    out = []
    for i, c in enumerate(closes):
        p = Decimal(c)
        sp = Decimal(spread)
        out.append(trailing_mod.Candle(ts=i, open=p, high=p + sp, low=p - sp, close=p))
    return out


def candles_fn(candles):
    return lambda symbol, tf_s, count: candles


def make_ctx(session, bot_id, spec, cache, broker, candles=None) -> StrategyContext:
    return StrategyContext(
        session=session, bot_id=bot_id, symbol=SYM, spec=spec,
        quote=cache.get(SYM), broker=broker,
        candles=candles_fn(candles if candles is not None else make_candles(["100"] * 20)),
        now=datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc),
    )


def make_strategy(**overrides) -> ThanosStrategy:
    params = ThanosParams(**overrides)
    return ThanosStrategy(params, ConversionPolicy())


def open_entries(session, bot_id, direction=None):
    from sqlalchemy import select
    from app.models import Entry, EntryStatus
    q = select(Entry).where(Entry.bot_id == bot_id, Entry.status == EntryStatus.OPEN.value)
    if direction:
        q = q.where(Entry.direction == direction)
    return list(session.execute(q).scalars())


def pending_orders(session, bot_id, direction=None):
    from sqlalchemy import select
    from app.models import Order, OrderStatus
    q = select(Order).where(Order.bot_id == bot_id, Order.status == OrderStatus.PENDING.value)
    if direction:
        q = q.where(Order.side == direction)
    return list(session.execute(q).scalars())
