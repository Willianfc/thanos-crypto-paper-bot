"""Backtest — replay de candles históricos pelo MESMO motor (spec §12).

Reutiliza PaperBroker + ThanosStrategy + contabilidade idênticos ao live.
Sessão sqlite em memória isola o experimento do banco de produção.

LIMITAÇÃO INTRABAR (documentada): candles OHLCV não revelam a ordem dos
eventos dentro do candle. Aproximação: cada candle gera 4 ticks sintéticos
(O → extremo oposto ao fechamento → extremo do fechamento → C). Spread é
modelado como `half_spread_ticks` do preço. Resultados são estimativas —
nunca trate como resultado de conta real.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.database.base import Base
from app.exchange.contracts import ContractSpec, ConversionPolicy
from app.exchange.market_data import MarketDataCache
from app.execution import accounting
from app.execution.paper_broker import PaperBroker
from app.execution.risk_manager import RiskManager
from app.models import Bot, BotStatus, Entry, EntryStatus, LedgerKind
from app.strategies.thanos.config import ThanosParams
from app.strategies.thanos.strategy import StrategyContext, ThanosStrategy
from app.strategies.thanos.trailing import Candle


@dataclass
class BacktestReport:
    symbol: str
    start_balance: Decimal
    final_balance: Decimal
    equity_curve: list[dict] = field(default_factory=list)
    trades: int = 0
    wins: int = 0
    realized_pnl: Decimal = Decimal(0)
    fees_paid: Decimal = Decimal(0)
    max_drawdown: Decimal = Decimal(0)
    open_entries_end: int = 0


class BacktestRunner:
    def __init__(self, spec: ContractSpec, params: ThanosParams,
                 settings: Settings | None = None, spread_ticks: Decimal = Decimal("1")):
        self.spec = spec
        self.params = params
        self.s = settings or Settings(taker_fee_rate=Decimal("0.0005"),
                                      market_data_stale_ms=10**12)
        self.spread = spread_ticks * spec.tick_size

    def run(self, candles: list[Candle]) -> BacktestReport:
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                               poolclass=StaticPool)
        Base.metadata.create_all(engine)
        session = sessionmaker(bind=engine, expire_on_commit=False)()
        try:
            return self._run(session, candles)
        finally:
            session.close()

    def _run(self, session, candles: list[Candle]) -> BacktestReport:
        bot = Bot(name="bt", strategy_type="thanos", status=BotStatus.RUNNING.value)
        session.add(bot)
        session.flush()
        accounting.record(session, bot.id, LedgerKind.DEPOSIT,
                          Decimal(str(self.s.initial_virtual_balance)), note="bt deposit")
        session.commit()

        cache = MarketDataCache(stale_ms=10**12)   # backtest: dado sempre "fresco"
        spec = self.spec
        broker = PaperBroker({spec.symbol: spec}, cache, RiskManager(self.s), self.s)
        strat = ThanosStrategy(self.params, ConversionPolicy())

        report = BacktestReport(symbol=spec.symbol,
                                start_balance=Decimal(str(self.s.initial_virtual_balance)),
                                final_balance=Decimal(0))
        history: list[Candle] = []
        peak = Decimal(str(self.s.initial_virtual_balance))

        def candles_provider(sym, tf_s, count):
            return history[-count:] if len(history) >= count else history[:]

        for c in candles:
            history.append(c)
            # 4 ticks intrabar: O → extremo contrário → extremo do fechamento → C
            first, second = (c.low, c.high) if c.close >= c.open else (c.high, c.low)
            for px in (c.open, first, second, c.close):
                half = self.spread / 2
                cache.update(spec.symbol, px - half, px + half, px)
                broker.on_tick(session, bot.id, spec.symbol)
                ctx = StrategyContext(
                    session=session, bot_id=bot.id, symbol=spec.symbol, spec=spec,
                    quote=cache.get(spec.symbol), broker=broker,
                    candles=candles_provider,
                    now=datetime.fromtimestamp(c.ts, tz=timezone.utc).replace(tzinfo=None),
                )
                strat.on_tick(ctx)
            session.commit()

            # métricas por candle
            from app.execution.portfolio import compute_state
            state = compute_state(session, bot.id, {spec.symbol: spec}, cache,
                                  accounting.get_balance(session, bot.id))
            peak = max(peak, state.equity)
            dd = peak - state.equity
            report.max_drawdown = max(report.max_drawdown, dd)
            report.equity_curve.append({
                "ts": c.ts, "equity": str(state.equity),
                "balance": str(state.balance), "drawdown": str(dd),
            })

        report.final_balance = accounting.get_balance(session, bot.id)
        closed = session.execute(
            select(Entry).where(Entry.bot_id == bot.id,
                                Entry.status != EntryStatus.OPEN.value)
        ).scalars().all()
        report.trades = len(closed)
        report.wins = sum(1 for e in closed if Decimal(str(e.realized_pnl)) > 0)
        report.realized_pnl = sum(Decimal(str(e.realized_pnl)) for e in closed)
        report.open_entries_end = len(session.execute(
            select(Entry).where(Entry.bot_id == bot.id,
                                Entry.status == EntryStatus.OPEN.value)
        ).scalars().all())
        from app.models import Ledger
        fee_rows = session.execute(
            select(Ledger.amount).where(Ledger.bot_id == bot.id, Ledger.kind == "fee")
        ).scalars().all()
        report.fees_paid = -sum(Decimal(str(f)) for f in fee_rows)
        return report


def fetch_candles(symbol: str, interval: str, limit: int) -> list[Candle]:
    """Busca candles reais da Gate.io para backtest."""
    from app.exchange.gate_client import GateRestClient
    client = GateRestClient()
    try:
        raw = client.candlesticks(symbol, interval=interval, limit=limit)
    finally:
        client.close()
    return [
        Candle(ts=int(c["t"]), open=Decimal(str(c["o"])), high=Decimal(str(c["h"])),
               low=Decimal(str(c["l"])), close=Decimal(str(c["c"])))
        for c in sorted(raw, key=lambda x: x["t"])
    ]
