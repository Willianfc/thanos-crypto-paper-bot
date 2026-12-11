"""Motor de execução — orquestra WS, broker, estratégia, scanner e persistência.

Ciclo (asyncio):
- GateWsClient alimenta MarketDataCache (book_ticker) → marca dirty por símbolo
- Loop a cada engine_tick_ms: por símbolo com dado fresco → broker.on_tick
  (liquidação, SL/TP, triggers) → strategy.on_tick → commit
- Tarefas periódicas: snapshot de equity, scanner, refresh de candles,
  funding, persistência de ticks

Recuperação: todo o estado vive no SQLite; no boot nada é recriado — a
estratégia re-deriva as decisões a partir de entradas/pendentes persistidos.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import SessionLocal
from app.exchange.contracts import ContractSpec, ConversionPolicy
from app.exchange.gate_client import GateRestClient
from app.exchange.gate_websocket import GateWsClient
from app.exchange.market_data import MarketDataCache
from app.execution.paper_broker import PaperBroker
from app.execution.risk_manager import RiskManager
from app.execution import accounting
from app.models import (
    Bot, BotStatus, Candle as CandleRow, Contract, EquityHistory,
    FundingEvent, LedgerKind, MarketTick, ScannerResult, StrategyConfig,
    utcnow,
)
from app.scanner import scanner as scanner_mod
from app.scanner.scanner import ScannerConfig
from app.strategies.thanos import trailing as trailing_mod
from app.strategies.thanos.config import ThanosParams
from app.strategies.thanos.strategy import StrategyContext, ThanosStrategy

log = logging.getLogger(__name__)


class TradingEngine:
    def __init__(self, settings: Settings | None = None):
        self.s = settings or get_settings()
        assert self.s.paper_only, "live trading não implementado nesta fase"
        self.cache = MarketDataCache(stale_ms=self.s.market_data_stale_ms)
        self.rest = GateRestClient()
        self.ws = GateWsClient(self.cache)
        self.specs: dict[str, ContractSpec] = {}
        self.risk = RiskManager(self.s)
        self.broker = PaperBroker(self.specs, self.cache, self.risk, self.s)
        self.bot_id: int | None = None
        self.strategy: ThanosStrategy | None = None
        self.params = ThanosParams()
        self.scanner_cfg = ScannerConfig()
        self._candles: dict[tuple[str, int], list[trailing_mod.Candle]] = {}
        self._dirty: set[str] = set()
        self._stop = asyncio.Event()
        self._tasks: list[asyncio.Task] = []
        self.universe: list[str] = []
        self.last_scan: datetime | None = None

    # ---------------- boot ----------------

    def bootstrap(self) -> None:
        """Sincroniza contratos, bot, saldo inicial e ticks via REST."""
        session = SessionLocal()
        try:
            self._sync_contracts(session)
            self.bot_id = self._ensure_bot(session)
            self._seed_ticks(session)
            session.commit()
        finally:
            session.close()

    def _sync_contracts(self, session: Session) -> None:
        raw = self.rest.list_contracts()
        for item in raw:
            try:
                spec = GateRestClient.to_contract_spec(item)
            except Exception as exc:  # noqa: BLE001
                log.warning("contrato inválido %s: %s", item.get("name"), exc)
                continue
            self.specs[spec.symbol] = spec
            row = session.get(Contract, spec.symbol)
            if row is None:
                row = Contract(symbol=spec.symbol)
                session.add(row)
            row.name = spec.symbol
            row.underlying = spec.underlying
            row.tick_size = spec.tick_size
            row.quanto_multiplier = spec.quanto_multiplier
            row.order_size_min = spec.order_size_min
            row.order_size_max = spec.order_size_max
            row.leverage_max = spec.leverage_max
            row.maint_margin_rate = spec.maint_margin_rate
            row.funding_interval_s = spec.funding_interval_s
            row.tradeable = spec.tradeable
            row.enable_trading = spec.enable_trading
            row.updated_at = utcnow()
        session.flush()
        log.info("contratos sincronizados: %d", len(self.specs))

    def _ensure_bot(self, session: Session) -> int:
        bot = session.execute(
            select(Bot).where(Bot.strategy_type == "thanos")
        ).scalar_one_or_none()
        if bot is None:
            bot = Bot(name="thanos", strategy_type="thanos", status=BotStatus.RUNNING.value)
            session.add(bot)
            session.flush()
        else:
            bot.status = BotStatus.RUNNING.value

        cfg = session.execute(
            select(StrategyConfig)
            .where(StrategyConfig.bot_id == bot.id, StrategyConfig.active.is_(True))
            .order_by(StrategyConfig.version.desc())
        ).scalar_one_or_none()
        if cfg is None:
            cfg = StrategyConfig(bot_id=bot.id, version=1,
                                 params=ThanosParams().model_dump(mode="json"),
                                 active=True)
            session.add(cfg)
            session.flush()
            accounting.record(session, bot.id, LedgerKind.DEPOSIT,
                              Decimal(str(self.s.initial_virtual_balance)),
                              note="saldo virtual inicial")
        self.params = ThanosParams(**cfg.params)
        self.strategy = ThanosStrategy(self.params, ConversionPolicy())
        # pico de equity histórico → drawdown sobrevive a reinícios
        # (MAX em Python: coluna é TEXT-decimal, MAX lexicográfico seria errado)
        equities = session.execute(
            select(EquityHistory.equity).where(EquityHistory.bot_id == bot.id)
        ).scalars().all()
        if equities:
            self.risk._peak_equity[bot.id] = max(Decimal(str(e)) for e in equities)
        session.flush()
        return bot.id

    def _seed_ticks(self, session: Session) -> None:
        try:
            for t in self.rest.tickers():
                sym = t.get("contract")
                if sym not in self.specs:
                    continue
                bid = Decimal(str(t.get("highest_bid") or 0))
                ask = Decimal(str(t.get("lowest_ask") or 0))
                if bid <= 0 or ask <= 0:
                    continue
                self.cache.update(sym, bid, ask,
                                  Decimal(str(t["last"])) if t.get("last") else None)
                row = session.get(MarketTick, sym)
                if row is None:
                    row = MarketTick(symbol=sym, bid=bid, ask=ask)
                    session.add(row)
                row.bid, row.ask = bid, ask
                row.last = Decimal(str(t["last"])) if t.get("last") else None
                row.volume_24h = Decimal(str(t["volume_24h"])) if t.get("volume_24h") else None
                row.funding_rate = Decimal(str(t["funding_rate"])) if t.get("funding_rate") else None
                row.mark_price = Decimal(str(t["mark_price"])) if t.get("mark_price") else None
                row.ts = utcnow()
                row.received_at = utcnow()
        except Exception as exc:  # noqa: BLE001
            log.warning("seed de ticks falhou: %s", exc)

    # ---------------- universo ----------------

    def choose_universe(self) -> list[str]:
        """Seleciona símbolos para operar: scanner → top N, fallback majors.

        Pré-filtra por volume (top ~40) para não chamar candles REST de
        todos os ~1000 contratos — evita rate-limit e latência absurda.
        """
        session = SessionLocal()
        try:
            shortlist = self._volume_shortlist(session, 40)
            if self.scanner_cfg.manual_include:
                shortlist = sorted(set(shortlist) | set(self.scanner_cfg.manual_include))
            results = scanner_mod.run_scan(
                session, self.specs, self.cache, self.candles_provider,
                self.scanner_cfg, symbols=shortlist,
            )
            session.commit()
            top = scanner_mod.best_candidates(results, self.s.risk_max_simultaneous_assets)
            if not top:
                top = [s for s in ("BTC_USDT", "ETH_USDT", "SOL_USDT") if s in self.specs]
            self.last_scan = datetime.now(timezone.utc)
            return top
        finally:
            session.close()

    def _volume_shortlist(self, session: Session, n: int) -> list[str]:
        """Top-N símbolos por volume 24h + qualquer um com posição aberta."""
        from app.models import Entry, EntryStatus
        ticks = session.execute(select(MarketTick)).scalars().all()
        by_vol = sorted(
            [t for t in ticks if t.volume_24h],
            key=lambda t: Decimal(str(t.volume_24h)), reverse=True,
        )
        short = [t.symbol for t in by_vol[:n] if t.symbol in self.specs]
        open_syms = session.execute(
            select(Entry.symbol).where(
                Entry.status == EntryStatus.OPEN.value).distinct()
        ).scalars().all()
        return sorted(set(short) | set(open_syms))

    # ---------------- candles ----------------

    def candles_provider(self, symbol: str, tf_s: int, count: int) -> list[trailing_mod.Candle]:
        cached = self._candles.get((symbol, tf_s))
        if cached is None or len(cached) < count:
            self._refresh_candles(symbol, tf_s, max(count, 200))
            cached = self._candles.get((symbol, tf_s))
        return (cached or [])[-count:] if cached else []

    def _refresh_candles(self, symbol: str, tf_s: int, count: int) -> None:
        interval = f"{tf_s // 60}m" if tf_s < 86400 else ("1d" if tf_s == 86400 else "1w")
        try:
            raw = self.rest.candlesticks(symbol, interval=interval, limit=count)
        except Exception as exc:  # noqa: BLE001
            log.warning("candles %s %s falhou: %s", symbol, interval, exc)
            return
        out = []
        for c in sorted(raw, key=lambda x: x["t"]):
            out.append(trailing_mod.Candle(
                ts=int(c["t"]),
                open=Decimal(str(c["o"])), high=Decimal(str(c["h"])),
                low=Decimal(str(c["l"])), close=Decimal(str(c["c"])),
            ))
        self._candles[(symbol, tf_s)] = out

    # ---------------- loop async ----------------

    async def start(self) -> None:
        self.ws.on_quote = self._on_quote
        self.ws.on_event = self._on_ws_event
        await self.ws.start()
        self._tasks = [
            asyncio.create_task(self._tick_loop()),
            asyncio.create_task(self._periodic(self.s.equity_sample_seconds, self._snapshot_equity)),
            asyncio.create_task(self._periodic(60, self._refresh_all_candles)),
            asyncio.create_task(self._periodic(self.s.scanner_interval_seconds, self._scan_task)),
            asyncio.create_task(self._periodic(60, self._persist_ticks)),
            asyncio.create_task(self._periodic(300, self._apply_funding)),
        ]

    async def stop(self) -> None:
        self._stop.set()
        for t in self._tasks:
            t.cancel()
        await self.ws.stop()
        self.rest.close()

    async def _on_quote(self, symbol: str) -> None:
        self._dirty.add(symbol)

    async def _on_ws_event(self, kind: str, payload: dict) -> None:
        if kind == "disconnected":
            self._dirty.clear()
            log.warning("ws desconectado — novas entradas bloqueadas até dados frescos")

    async def _tick_loop(self) -> None:
        tick = self.s.engine_tick_ms / 1000
        while not self._stop.is_set():
            dirty, self._dirty = self._dirty, set()
            if self.bot_id and self.strategy:
                session = SessionLocal()
                try:
                    for sym in dirty:
                        if not self.cache.is_fresh(sym):
                            continue
                        self.broker.on_tick(session, self.bot_id, sym)
                        q = self.cache.get(sym)
                        if q:
                            ctx = StrategyContext(
                                session=session, bot_id=self.bot_id, symbol=sym,
                                spec=self.specs[sym], quote=q, broker=self.broker,
                                candles=self.candles_provider, now=datetime.now(timezone.utc),
                            )
                            self.strategy.on_tick(ctx)
                    session.commit()
                except Exception:  # noqa: BLE001
                    session.rollback()
                    log.exception("erro no tick loop")
                finally:
                    session.close()
            await asyncio.sleep(tick)

    async def _periodic(self, seconds: float, fn) -> None:
        while not self._stop.is_set():
            try:
                await asyncio.to_thread(fn)
            except Exception:  # noqa: BLE001
                log.exception("tarefa periódica %s falhou", fn.__name__)
            await asyncio.sleep(seconds)

    def _snapshot_equity(self) -> None:
        if not self.bot_id:
            return
        session = SessionLocal()
        try:
            state = self.broker.portfolio_state(session, self.bot_id)
            dd = self.risk.current_drawdown(self.bot_id, state.equity)
            session.add(EquityHistory(
                bot_id=self.bot_id, balance=state.balance, equity=state.equity,
                margin_used=state.margin_used, free_margin=state.free_margin,
                exposure=state.exposure, unrealized_pnl=state.unrealized_pnl,
                drawdown=dd,
            ))
            session.commit()
        finally:
            session.close()

    def _refresh_all_candles(self) -> None:
        for sym in self.universe or list(self.specs)[:5]:
            for tf in {self.params.tf_default_s,
                       trailing_mod._tf_seconds(self.params.Timeframe_fractals_or_candles,
                                                self.params.tf_default_s),
                       self.scanner_cfg.candle_tf_s}:
                self._refresh_candles(sym, tf, 200)

    def _scan_task(self) -> None:
        self.universe = self.choose_universe()
        if self.universe:
            self.ws.subscribe(self.universe)

    def _persist_ticks(self) -> None:
        session = SessionLocal()
        try:
            for sym, q in self.cache.quotes.items():
                row = session.get(MarketTick, sym)
                if row is None:
                    row = MarketTick(symbol=sym, bid=q.bid, ask=q.ask)
                    session.add(row)
                row.bid, row.ask, row.last = q.bid, q.ask, q.last
                row.ts = utcnow()
                row.received_at = utcnow()
            session.commit()
        finally:
            session.close()

    def _apply_funding(self) -> None:
        """Funding periódico sobre posições abertas (nocional × rate)."""
        if not self.bot_id:
            return
        session = SessionLocal()
        try:
            from app.execution.portfolio import open_entries, DIR_SIGN
            for sym, spec in self.specs.items():
                tick = session.get(MarketTick, sym)
                if not tick or tick.funding_rate is None:
                    continue
                rate = Decimal(str(tick.funding_rate))
                if rate == 0:
                    continue
                last_key = f"funding_last_{sym}"
                # aplicação por intervalo do contrato — guarda último ts em bot_state
                from app.models import BotState
                st_row = session.get(BotState, (self.bot_id, last_key))
                now = datetime.now(timezone.utc)
                last = datetime.fromisoformat(st_row.value["ts"]) if st_row else None
                if last and (now - last).total_seconds() < spec.funding_interval_s:
                    continue
                total = Decimal(0)
                for e in open_entries(session, self.bot_id, sym):
                    q = self.cache.get(sym)
                    if not q:
                        continue
                    mark = (q.bid + q.ask) / 2
                    notional = spec.notional(mark, e.qty_remaining)
                    total += -rate * notional * DIR_SIGN[e.direction]
                if total:
                    row = accounting.record(session, self.bot_id, LedgerKind.FUNDING, total,
                                            ref_type="funding", ref_id=sym,
                                            note=f"rate {rate}")
                    session.add(FundingEvent(bot_id=self.bot_id, symbol=sym,
                                             rate=rate, notional=abs(total / rate) if rate else 0,
                                             amount=total, ledger_id=row.id))
                session.merge(BotState(bot_id=self.bot_id, key=last_key,
                                       value={"ts": now.isoformat()}))
            session.commit()
        finally:
            session.close()
