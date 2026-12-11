"""Especificações de contrato Gate.io + política de conversão MQL4.

Política de conversão (THANOS_ORIGINAL_ANALYSIS.md §11):
- "1 ponto" MQL4 = `point_value` do contrato. Default: `tick_size`
  (order_price_round). Configurável por símbolo via `point_overrides`.
- Tamanho: `Order_lotsize` (lotes MQL4) NÃO é quantidade cripto. O port usa
  `base_contracts` (inteiro) como unidade base, respeitando `order_size_min`.
- tickvalue MQL4 ≡ valor em USDT de 1 tick por contrato =
  `tick_size × quanto_multiplier` para contratos lineares USDT.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class ContractSpec:
    symbol: str
    underlying: str
    tick_size: Decimal          # order_price_round
    quanto_multiplier: Decimal  # valor do contrato em unidades do underlying
    order_size_min: int
    order_size_max: int | None
    leverage_max: int | None
    maint_margin_rate: Decimal  # taxa de margem de manutenção (estimada/oficial)
    funding_interval_s: int
    tradeable: bool
    enable_trading: bool

    @property
    def notional_per_contract(self) -> Decimal:
        """USDT por contrato por unidade de preço (quanto linear)."""
        return self.quanto_multiplier

    def tick_value(self) -> Decimal:
        """USDT ganho/perdido por contrato quando o preço anda 1 tick."""
        return self.tick_size * self.quanto_multiplier

    def notional(self, price: Decimal, contracts: int) -> Decimal:
        return price * self.quanto_multiplier * contracts

    def margin_initial(self, price: Decimal, contracts: int, leverage: int) -> Decimal:
        return self.notional(price, contracts) / Decimal(leverage)

    def pnl(self, direction: int, entry: Decimal, exit_: Decimal, contracts: int) -> Decimal:
        """direction: +1 long, −1 short."""
        return (exit_ - entry) * self.quanto_multiplier * contracts * direction

    def points_to_price(self, points: Decimal, point_value: Decimal | None = None) -> Decimal:
        return points * (point_value if point_value is not None else self.tick_size)

    def round_price(self, price: Decimal) -> Decimal:
        tick = self.tick_size
        if tick <= 0:
            return price
        return (price / tick).to_integral_value() * tick


@dataclass
class ConversionPolicy:
    """Conversão por contrato entre unidades MQL4 e unidades Gate.io."""

    point_overrides: dict[str, Decimal] = field(default_factory=dict)

    def point_value(self, spec: ContractSpec) -> Decimal:
        return self.point_overrides.get(spec.symbol, spec.tick_size)
