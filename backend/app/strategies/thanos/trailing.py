"""Trailing stop — três modos (spec §4):

- "off"       : desligado (default — baseline de compatibilidade)
- "compat"    : reproduz o original — candidato único por direção, gatilho na
                média da cesta, assimetria D1 preservada
- "corrected" : trailing individual por entrada, simétrico, com histórico

Candidato de SL (f0_3, linhas 652–744):
  type > 2 → distância fixa de `type` pontos do Bid/Ask
  type = 2 → fractal mais recente ± padding (TF configurado)
  type = 1 → extremo de candle: iLow − padding (buy) / iHigh + padding (sell),
             o mais recente que respeite STOPLEVEL do preço de referência
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.strategies.thanos.config import ThanosParams


@dataclass
class Candle:
    ts: int
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal


def _tf_seconds(minutes: int, default_s: int) -> int:
    """f0_0: normaliza TF; 0 → TF 'do gráfico'."""
    valid = [1, 5, 15, 30, 60, 240, 1440, 10080, 43200]
    if minutes == 0:
        return default_s
    for v in valid:
        if minutes <= v:
            return v * 60
    return 43200 * 60


def candle_sl_candidate(direction: str, candles: list[Candle], ref_price: Decimal,
                        padding_pts: Decimal, pv: Decimal, stoplevel_pts: Decimal) -> Decimal | None:
    """f0_3 tipo 1 — varredura de até 500 candles (mais recente → antigo)."""
    pad = padding_pts * pv
    limit = stoplevel_pts * pv
    for c in reversed(candles[-500:]):
        if direction == "long":
            cand = c.low - pad
            if ref_price - limit > cand:
                return cand
        else:
            cand = c.high + pad
            if ref_price + limit < cand:
                return cand
    return None


def fractal_sl_candidate(direction: str, candles: list[Candle], ref_price: Decimal,
                         padding_pts: Decimal, pv: Decimal, stoplevel_pts: Decimal) -> Decimal | None:
    """f0_3 tipo 2 — fractal de 5 barras mais recente (até 100 barras)."""
    pad = padding_pts * pv
    limit = stoplevel_pts * pv
    n = len(candles)
    # fractal em i exige 2 barras à direita → varrer de n-3 até 2
    for i in range(n - 3, max(n - 103, 1), -1):
        window = candles[i - 2:i + 3]
        if direction == "long":
            f = min(c.low for c in window)
            if candles[i].low == f:
                cand = f - pad
                if ref_price - limit > cand:
                    return cand
        else:
            f = max(c.high for c in window)
            if candles[i].high == f:
                cand = f + pad
                if ref_price + limit < cand:
                    return cand
    return None


def points_sl_candidate(direction: str, ref_price: Decimal, type_value: Decimal, pv: Decimal) -> Decimal:
    dist = type_value * pv
    return ref_price - dist if direction == "long" else ref_price + dist


def sl_candidate(p: ThanosParams, direction: str, candles: list[Candle],
                 ref_price: Decimal, pv: Decimal) -> Decimal | None:
    """Despacha por Trailing_type como f0_3."""
    t = Decimal(p.Trailing_type)
    if t > 2:
        return points_sl_candidate(direction, ref_price, t, pv)
    if t == 2:
        return fractal_sl_candidate(direction, candles, ref_price,
                                    p.Padding_by_fractals_or_candles, pv, p.stop_level_points)
    if t == 1:
        return candle_sl_candidate(direction, candles, ref_price,
                                   p.Padding_by_fractals_or_candles, pv, p.stop_level_points)
    return None


# ---------------- condições de aplicação ----------------

def compat_apply_long(p: ThanosParams, cand: Decimal, cur_sl: Decimal,
                      basket_avg: Decimal, bid: Decimal, pv: Decimal) -> bool:
    """Linha 441 — réplica exata (inclusive exigência da média da cesta)."""
    return (
        cand >= basket_avg + p.Minimum_trailing_profit * pv
        and cand > cur_sl + p.Trailing_step * pv
        and (bid - cand) / pv > p.stop_level_points
    )


def compat_apply_short(p: ThanosParams, cand: Decimal, cur_sl: Decimal | None,
                       basket_avg: Decimal, ask: Decimal, pv: Decimal) -> bool:
    """Linha 447 — (A && B) || (C && D): assimetria D1 preservada."""
    a_b = (
        cand <= basket_avg - p.Minimum_trailing_profit * pv
        and cur_sl is not None
        and cand < cur_sl - p.Trailing_step * pv
    )
    c_d = cur_sl is None and (cand - ask) / pv > p.stop_level_points
    return a_b or c_d


def corrected_apply(p: ThanosParams, direction: str, cand: Decimal,
                    cur_sl: Decimal | None, entry_price: Decimal,
                    bid: Decimal, ask: Decimal, pv: Decimal) -> bool:
    """Trailing individual corrigido (spec §4):

    - ativa quando a ENTRADA tem ≥ Minimum_trailing_profit pontos de lucro
    - só avança o SL (ratchet), respeitando Trailing_step e STOPLEVEL
    - simétrico nas duas direções (corrige D1/D2/D10)
    """
    ref = bid if direction == "long" else ask
    profit_ok = (ref - entry_price >= p.Minimum_trailing_profit * pv) if direction == "long" \
        else (entry_price - ref >= p.Minimum_trailing_profit * pv)
    if not profit_ok:
        return False
    if direction == "long":
        advance = cur_sl is None or cand > cur_sl + p.Trailing_step * pv
        distance_ok = (bid - cand) / pv > p.stop_level_points
        return advance and distance_ok and cand < bid
    advance = cur_sl is None or cand < cur_sl - p.Trailing_step * pv
    distance_ok = (cand - ask) / pv > p.stop_level_points
    return advance and distance_ok and cand > ask
