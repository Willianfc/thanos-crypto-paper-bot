"""Cache de dados de mercado em tempo real com controle de staleness.

Regras (plano.md §8):
- Execuções só podem usar dados frescos (< market_data_stale_ms).
- Dados velhos marcam o símbolo como stale → bloqueio de novas entradas e de
  triggers de pendentes até reconciliação.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class Quote:
    bid: Decimal
    ask: Decimal
    last: Decimal | None = None
    ts_ms: int = 0  # epoch ms do evento de mercado (ou recebimento)


@dataclass
class MarketDataCache:
    stale_ms: int = 3000
    quotes: dict[str, Quote] = field(default_factory=dict)

    @staticmethod
    def now_ms() -> int:
        return int(time.time() * 1000)

    def update(self, symbol: str, bid: Decimal, ask: Decimal,
               last: Decimal | None = None, ts_ms: int | None = None) -> None:
        self.quotes[symbol] = Quote(bid=bid, ask=ask, last=last,
                                    ts_ms=ts_ms or self.now_ms())

    def get(self, symbol: str) -> Quote | None:
        return self.quotes.get(symbol)

    def is_fresh(self, symbol: str, now_ms: int | None = None) -> bool:
        q = self.quotes.get(symbol)
        if q is None:
            return False
        return (now_ms or self.now_ms()) - q.ts_ms <= self.stale_ms

    def mid(self, symbol: str) -> Decimal | None:
        q = self.quotes.get(symbol)
        if q is None:
            return None
        return (q.bid + q.ask) / 2

    def spread(self, symbol: str) -> Decimal | None:
        q = self.quotes.get(symbol)
        if q is None:
            return None
        return q.ask - q.bid
