"""Progressão de tamanho da grade (spec §3.3).

Fórmula MQL4 (linhas 515–516, 535–536):
    lots_n = Order_lotsize × Multiply^n + n × Increase
Conversão p/ contratos Gate.io (inteiro):
    contracts_n = round( lots_n / Order_lotsize × base_contracts )
com piso em `order_size_min` do contrato. `base_contracts` é a ponte
"lote MQL4 → contrato" — nunca interpretar 0.1 como quantidade cripto.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from app.exchange.contracts import ContractSpec
from app.strategies.thanos.config import ThanosParams


def grid_lots(params: ThanosParams, open_count: int) -> Decimal:
    """Réplica exata da progressão do original."""
    n = Decimal(open_count)
    lots = params.Order_lotsize * (params.Multiply_lotsize_by ** open_count) + n * params.Increase_lotsize_by
    q = Decimal(1).scaleb(-params.Round_lotsize_to_decimals)
    return lots.quantize(q, rounding=ROUND_HALF_UP)


def contracts_for_level(params: ThanosParams, spec: ContractSpec, open_count: int) -> int:
    if open_count <= 0:
        return max(spec.order_size_min, params.base_contracts)
    lots = grid_lots(params, open_count)
    ratio = lots / params.Order_lotsize if params.Order_lotsize > 0 else Decimal(open_count)
    contracts = int((ratio * params.base_contracts).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return max(spec.order_size_min, contracts)
