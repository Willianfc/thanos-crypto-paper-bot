"""WebSocket Gate.io Futures v4 — canais públicos.

Assinaturas:
- futures.book_ticker  : melhor bid/ask por contrato (fonte de execução)
- futures.tickers      : mark price, funding, volume (telemetria/scanner)

Reconexão com backoff; ao cair, marca símbolos como stale via ausência de
updates (MarketDataCache.is_fresh falha naturalmente) e dispara callback
para o engine bloquear entradas e reconciliar (plano.md §8).
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from decimal import Decimal
from typing import Awaitable, Callable

import websockets
from websockets.asyncio.client import ClientConnection

from app.core.config import get_settings
from app.exchange.market_data import MarketDataCache

log = logging.getLogger(__name__)

QuoteCallback = Callable[[str], Awaitable[None] | None]
EventCallback = Callable[[str, dict], Awaitable[None] | None]


class GateWsClient:
    def __init__(self, cache: MarketDataCache, url: str | None = None):
        s = get_settings()
        self.url = url or s.gate_ws_url
        self.cache = cache
        self.symbols: set[str] = set()
        self.on_quote: QuoteCallback | None = None
        self.on_event: EventCallback | None = None  # ex. ("disconnected", {...})
        self._ws: ClientConnection | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._stop = asyncio.Event()
        self._task: asyncio.Task | None = None
        self.connected = False

    def subscribe(self, symbols: list[str]) -> None:
        """Thread-safe: pode ser chamado de threads do executor (scan task)."""
        new = set(symbols) - self.symbols
        self.symbols |= set(symbols)
        if new and self.connected and self._ws and self._loop:
            asyncio.run_coroutine_threadsafe(
                self._send_subs(sorted(new)), self._loop)

    async def start(self) -> None:
        self._stop.clear()
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        self._stop.set()
        if self._task:
            await asyncio.wait([self._task], timeout=5)
        if self._ws:
            await self._ws.close()

    # ---------------- interno ----------------

    async def _run(self) -> None:
        self._loop = asyncio.get_running_loop()
        backoff = 1.0
        while not self._stop.is_set():
            try:
                async with websockets.connect(self.url, ping_interval=None) as ws:
                    self._ws = ws
                    self.connected = True
                    backoff = 1.0
                    log.info("gate ws conectado", extra={"context": {"url": self.url}})
                    if self.symbols:
                        await self._send_subs(sorted(self.symbols))
                    await self._notify("connected", {"symbols": sorted(self.symbols)})
                    ping_task = asyncio.create_task(self._ping_loop(ws))
                    try:
                        await self._consume(ws)
                    finally:
                        ping_task.cancel()
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 — reconexão intencional
                log.warning("gate ws erro: %s", exc)
            finally:
                self.connected = False
                self._ws = None
                await self._notify("disconnected", {})
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 30.0)

    async def _ping_loop(self, ws: ClientConnection) -> None:
        while True:
            await asyncio.sleep(25)
            try:
                await ws.send(json.dumps({
                    "time": int(time.time()),
                    "channel": "futures.ping",
                }))
            except Exception:
                return

    async def _send_subs(self, symbols: list[str]) -> None:
        assert self._ws is not None
        for channel in ("futures.book_ticker", "futures.tickers"):
            await self._ws.send(json.dumps({
                "time": int(time.time()),
                "channel": channel,
                "event": "subscribe",
                "payload": symbols,
            }))

    async def _consume(self, ws: ClientConnection) -> None:
        async for raw in ws:
            msg = json.loads(raw)
            if msg.get("event") in ("subscribe", "unsubscribe"):
                err = msg.get("error")
                if err:
                    log.warning("ws %s erro: %s (canal=%s)",
                                msg.get("event"), err, msg.get("channel"))
                continue
            channel = msg.get("channel")
            if channel == "futures.book_ticker":
                result = msg.get("result") or {}
                symbol = result.get("s")
                if not symbol:
                    continue
                bid = Decimal(str(result.get("b", "0")))
                ask = Decimal(str(result.get("a", "0")))
                if bid > 0 and ask > 0:
                    self.cache.update(symbol, bid, ask)
                    cb = self.on_quote
                    if cb:
                        r = cb(symbol)
                        if asyncio.iscoroutine(r):
                            await r
            elif channel == "futures.tickers":
                result = msg.get("result") or []
                if isinstance(result, dict):
                    result = [result]
                for item in result:
                    symbol = item.get("contract")
                    if not symbol:
                        continue
                    last = item.get("last")
                    last_d = Decimal(str(last)) if last not in (None, "") else None
                    q = self.cache.get(symbol)
                    if q and last_d:
                        self.cache.update(symbol, q.bid, q.ask, last_d)
                    await self._notify("ticker", {"symbol": symbol, "data": item})

    async def _notify(self, kind: str, payload: dict) -> None:
        cb = self.on_event
        if cb:
            r = cb(kind, payload)
            if asyncio.iscoroutine(r):
                await r
