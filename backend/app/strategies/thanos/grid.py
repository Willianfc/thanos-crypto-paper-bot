"""Grid — preço-alvo e reposicionamento das pendentes STOP.

Réplica fiel das linhas 505–544 (novas pendentes) e 559–578 (movimento) do
MQL4, com parênteses explícitos onde a descompilação depende de precedência
(defeito D4). Todas as distâncias vêm multiplicadas por `pv` (point_value).

Regra de trigger (spec §3.2): BUYSTOP dispara quando `ask >= trigger`;
SELLSTOP quando `bid <= trigger`. O broker executa.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.strategies.thanos.basket import DirectionState
from app.strategies.thanos.config import ThanosParams


@dataclass
class PlacementDecision:
    place: bool
    trigger: Decimal | None = None
    reason: str = ""


def _v(x: Decimal | None) -> Decimal:
    return Decimal(0) if x is None else x


def new_long_trigger(p: ThanosParams, pv: Decimal, st: DirectionState,
                     ask: Decimal, rsi_value: Decimal | None) -> PlacementDecision:
    """Linhas 505–514 — alvo do BUYSTOP."""
    if st.count == 0:
        if (rsi_value is not None and rsi_value < p.Oversold_zone) or not p.Opening_1_order_on_indicators:
            return PlacementDecision(True, ask + p.First_step * pv, "first")
        return PlacementDecision(False, reason="rsi gate")
    target = ask + p.Minimum_price_distance * pv
    if st.min_price is not None and target < st.min_price - p.Distance_between_orders * pv:
        target = ask + p.Distance_between_orders * pv
    return PlacementDecision(True, target, "grid")


def should_place_long(p: ThanosParams, pv: Decimal, st: DirectionState,
                      target: Decimal | None) -> bool:
    """Condição da linha 513–514 com precedência explícita (D4):

    A || (B && C && trend) || (D && E && F)
    """
    if target is None or target == 0:
        return False
    dist = p.Distance_between_orders * pv
    if st.count == 0:                                                    # A
        return True
    if (st.extreme_incl_pending is not None                              # B && C && trend
            and target >= st.extreme_incl_pending + dist
            and p.Open_order_on_trend):
        return True
    if (st.min_price is not None                                         # D && E && F
            and target <= st.min_price - dist
            and target != 0):
        return True
    return False


def new_short_trigger(p: ThanosParams, pv: Decimal, st: DirectionState,
                      bid: Decimal, rsi_value: Decimal | None) -> PlacementDecision:
    """Linhas 525–534 — alvo do SELLSTOP (espelhado)."""
    if st.count == 0:
        if (rsi_value is not None and rsi_value > p.Overbought_zone) or not p.Opening_1_order_on_indicators:
            return PlacementDecision(True, bid - p.First_step * pv, "first")
        return PlacementDecision(False, reason="rsi gate")
    target = bid - p.Minimum_price_distance * pv
    if st.max_price is not None and target > st.max_price + p.Distance_between_orders * pv:
        target = bid - p.Distance_between_orders * pv
    return PlacementDecision(True, target, "grid")


def should_place_short(p: ThanosParams, pv: Decimal, st: DirectionState,
                       target: Decimal | None) -> bool:
    """Linha 533–534 espelhada."""
    if target is None or target == 0:
        return False
    dist = p.Distance_between_orders * pv
    if st.count == 0:
        return True
    if (st.extreme_incl_pending is not None
            and target <= st.extreme_incl_pending - dist
            and p.Open_order_on_trend):
        return True
    if (st.max_price is not None
            and target >= st.max_price + dist
            and target != 0):
        return True
    return False


def moved_long_target(p: ThanosParams, pv: Decimal, st: DirectionState, ask: Decimal) -> Decimal:
    """Alvo do BUYSTOP ao mover pendente existente (linha 560–561)."""
    if st.count == 0:
        return ask + p.First_step * pv
    return ask + p.Minimum_price_distance * pv


def should_move_long(p: ThanosParams, pv: Decimal, st: DirectionState,
                     old_trigger: Decimal, target: Decimal) -> bool:
    """Linhas 562–564 — (A && B) || C || (D && E) || F || G."""
    dist = p.Distance_between_orders * pv
    below_min = st.min_price is not None and target <= st.min_price - dist
    return (
        (old_trigger - p.Move_step * pv > target and below_min)      # A && B
        or st.min_price is None                                      # C
        or (p.Open_order_on_trend and st.count == 0)                 # D && E
        or (st.max_price is not None and target >= st.max_price + dist)  # F
        or below_min                                                 # G
    )


def moved_short_target(p: ThanosParams, pv: Decimal, st: DirectionState, bid: Decimal) -> Decimal:
    if st.count == 0:
        return bid - p.First_step * pv
    return bid - p.Minimum_price_distance * pv


def should_move_short(p: ThanosParams, pv: Decimal, st: DirectionState,
                      old_trigger: Decimal, target: Decimal) -> bool:
    """Linhas 572–574 espelhadas."""
    dist = p.Distance_between_orders * pv
    above_max = st.max_price is not None and target >= st.max_price + dist
    return (
        (old_trigger + p.Move_step * pv < target and above_max)
        or st.max_price is None
        or (p.Open_order_on_trend and st.count == 0)
        or (st.min_price is not None and target <= st.min_price - dist)
        or above_max
    )
