"""Indicadores — RSI (compat: barra corrente, defeito D6 documentado)."""
from __future__ import annotations

from decimal import Decimal
from typing import Sequence


def rsi(closes: Sequence[Decimal], period: int) -> Decimal | None:
    """RSI clássico (Wilder). Precisa de period+1 closes, mais recente por último."""
    if len(closes) < period + 1:
        return None
    gains = Decimal(0)
    losses = Decimal(0)
    for i in range(-period, 0):
        diff = closes[i] - closes[i - 1]
        if diff > 0:
            gains += diff
        else:
            losses -= diff
    if losses == 0:
        return Decimal(100)
    rs = (gains / period) / (losses / period)
    return Decimal(100) - Decimal(100) / (1 + rs)


def trading_hours_ok(now_hour: int, start: int, end: int) -> bool:
    """f0_6 (linhas 788–798): 0→24, suporta janela cruzando meia-noite."""
    if start == 0:
        start = 24
    if end == 0:
        end = 24
    hour = 24 if now_hour == 0 else now_hour
    if start < end:
        return start <= hour < end
    if start > end:
        return not (hour < start and hour >= end)
    return True
