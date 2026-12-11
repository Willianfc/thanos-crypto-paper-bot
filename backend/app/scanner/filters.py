"""Filtros de elegibilidade do scanner (spec §7).

Cada filtro retorna (passou, motivo). Motivos são strings estáveis —
persistidos em `scanner_results.reasons` para auditoria.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass
class FilterResult:
    passed: bool
    reason: str | None = None


def f_tradeable(enable_trading: bool, in_delisting: bool) -> FilterResult:
    if in_delisting:
        return FilterResult(False, "em_deslistagem")
    if not enable_trading:
        return FilterResult(False, "trading_desabilitado")
    return FilterResult(True)


def f_stale(is_fresh: bool) -> FilterResult:
    return FilterResult(is_fresh, None if is_fresh else "dados_desatualizados")


def f_spread(spread: Decimal | None, ref_price: Decimal | None,
             max_spread_pct: Decimal) -> FilterResult:
    if spread is None or ref_price in (None, Decimal(0)):
        return FilterResult(False, "sem_book")
    pct = spread / ref_price * 100
    if pct > max_spread_pct:
        return FilterResult(False, f"spread_alto:{pct:.4f}%")
    return FilterResult(True)


def f_volume(volume_24h: Decimal | None, min_volume: Decimal) -> FilterResult:
    if volume_24h is None or volume_24h < min_volume:
        return FilterResult(False, "volume_baixo")
    return FilterResult(True)


def f_min_contract_affordable(spec_tick: Decimal, quanto: Decimal, price: Decimal,
                              min_contracts: int, max_margin_per_asset: Decimal,
                              leverage: int) -> FilterResult:
    """O contrato mínimo precisa caber na margem por ativo."""
    notional = price * quanto * min_contracts
    margin = notional / leverage
    if margin > max_margin_per_asset:
        return FilterResult(False, "contrato_min_excede_margem")
    return FilterResult(True)


def f_volatility(vol_pct: Decimal | None, min_v: Decimal, max_v: Decimal) -> FilterResult:
    if vol_pct is None:
        return FilterResult(False, "volatilidade_indisponivel")
    if vol_pct < min_v:
        return FilterResult(False, "volatilidade_baixa")
    if vol_pct > max_v:
        return FilterResult(False, "volatilidade_excessiva")
    return FilterResult(True)
