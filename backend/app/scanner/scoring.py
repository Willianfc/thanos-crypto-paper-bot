"""Pontuação de adequação 0–100 (spec §7).

Pesos: grid-friendly 30 | liquidez/spread 25 | volatilidade 20 |
custos/funding 15 | risco de tendência 10.

Definições matemáticas (documentadas em SCANNER_RULES.md):
- grid_score   : razão entre amplitude de oscilação intrabar e deslocamento
                 líquido do período — mercados laterais pontuam alto.
                 sum(|close[i]-close[i-1]|) / (|close[-1]-close[0]| + eps),
                 normalizado para [0,1] via min(1, ratio/20)
- liq_score    : log-volume normalizado entre min_vol e max_vol referência
- spread_score : 1 - spread_pct/max_spread_pct (clip [0,1])
- vol_score    : gaussiana centrada no meio da faixa ideal
- funding_score: 1 - min(1, |funding|/funding_ref)
- trend_score  : 1 - força do ADX simplificado normalizado (tendência baixa
                 favorece grid)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Sequence

WEIGHTS = {"grid": 30, "liq": 25, "vol": 20, "funding": 15, "trend": 10}


def clamp01(x: Decimal) -> Decimal:
    return max(Decimal(0), min(Decimal(1), x))


def grid_score(closes: Sequence[Decimal]) -> Decimal:
    if len(closes) < 3:
        return Decimal(0)
    path = sum(abs(closes[i] - closes[i - 1]) for i in range(1, len(closes)))
    net = abs(closes[-1] - closes[0])
    ratio = path / (net + Decimal("1e-12"))
    return clamp01(ratio / 20)


def liquidity_score(volume_24h: Decimal | None, ref_min: Decimal, ref_max: Decimal) -> Decimal:
    if volume_24h is None or volume_24h <= 0:
        return Decimal(0)
    v = max(volume_24h, Decimal(1))
    import math
    lo, hi = math.log10(float(ref_min)), math.log10(float(ref_max))
    x = (math.log10(float(v)) - lo) / max(hi - lo, Decimal("1e-9") and 1e-9)
    return clamp01(Decimal(str(x)))


def spread_score(spread_pct: Decimal | None, max_spread_pct: Decimal) -> Decimal:
    if spread_pct is None:
        return Decimal(0)
    return clamp01(1 - spread_pct / max_spread_pct)


def volatility_score(vol_pct: Decimal | None, v_min: Decimal, v_max: Decimal) -> Decimal:
    if vol_pct is None:
        return Decimal(0)
    import math
    mid = (v_min + v_max) / 2
    sigma = (v_max - v_min) / 4
    if sigma <= 0:
        return Decimal(0)
    z = float((vol_pct - mid) / sigma)
    return clamp01(Decimal(str(math.exp(-0.5 * z * z))))


def funding_score(rate: Decimal | None, ref: Decimal = Decimal("0.001")) -> Decimal:
    if rate is None:
        return Decimal("0.5")
    return clamp01(1 - abs(rate) / ref)


def trend_score(closes: Sequence[Decimal]) -> Decimal:
    """1 − força de tendência: compara deslocamento líquido com o range total."""
    if len(closes) < 5:
        return Decimal("0.5")
    net = abs(closes[-1] - closes[0])
    rng = max(closes) - min(closes)
    if rng <= 0:
        return Decimal(1)
    return clamp01(1 - net / rng)


@dataclass
class ScoreBreakdown:
    total: Decimal
    components: dict[str, Decimal] = field(default_factory=dict)


def total_score(components: dict[str, Decimal]) -> ScoreBreakdown:
    total = sum(components[k] * WEIGHTS[k] for k in WEIGHTS if k in components)
    return ScoreBreakdown(total=total.quantize(Decimal("0.0001")), components=components)
