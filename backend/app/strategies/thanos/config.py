"""Parâmetros do Thanos — nomes preservados do MQL4 (spec §3.1).

ATENÇÃO: defaults são os do código original, NÃO valores seguros para cripto.
A camada de conversão (ContractSpec/ConversionPolicy) mapeia "pontos" e
"lotes" para unidades Gate.io.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class ThanosParams(BaseModel):
    # --- direções / primeira ordem ---
    Allow_BUY: bool = True
    Allow_SELL: bool = True
    EA_makes_first_order: bool = True
    Open_order_on_trend: bool = False

    # --- distâncias (pontos → point_value do contrato) ---
    First_step: Decimal = Decimal("10")
    Minimum_price_distance: Decimal = Decimal("30")
    Move_step: Decimal = Decimal("5")
    Distance_between_orders: Decimal = Decimal("30")

    # --- limites por direção (em moeda da conta = USDT) ---
    Maximum_allowed_loss: Decimal = Decimal("100000")
    Close_loss_by_drawdown: Decimal = Decimal("10")
    Loss_for_closing: Decimal = Decimal("100000")

    # --- progressão de tamanho ---
    Order_lotsize: Decimal = Decimal("0.1")
    Increase_lotsize_by: Decimal = Decimal("0")
    Multiply_lotsize_by: Decimal = Decimal("1.5")
    Round_lotsize_to_decimals: int = 2

    # --- fechamento por lucro ---
    Profit_for_closing_2_directions: Decimal = Decimal("10")
    Profit_for_closing_1_direction: Decimal = Decimal("50")
    Auto_calculated_profit: Decimal = Decimal("50")  # 0 → usa o fixo acima

    # --- trailing ---
    Trailing_type: int = 1            # 0=off 1=candles 2=fractals >2=pontos
    Trailing_step: Decimal = Decimal("0")
    Minimum_trailing_profit: Decimal = Decimal("10")
    Padding_by_fractals_or_candles: Decimal = Decimal("0")
    Timeframe_fractals_or_candles: int = 15  # minutos

    # --- SL/TP individuais (pontos; 0=off) ---
    Stoploss: Decimal = Decimal("0")
    Takeprofit: Decimal = Decimal("0")

    # --- RSI (gate da 1ª entrada) ---
    Opening_1_order_on_indicators: bool = False
    Oversold_zone: Decimal = Decimal("15")
    Overbought_zone: Decimal = Decimal("85")
    RSI_Period: int = 5
    Timeframe_indicator: int = 0      # 0 = TF "do gráfico" → tf_default_s

    # --- horário ---
    StartHour: int = 0
    EndHour: int = 24

    Magic: int = 777

    # --- adaptação cripto (não existem no MQL4) ---
    base_contracts: int = 1           # contratos equivalentes a Order_lotsize
    stop_level_points: Decimal = Decimal("1")   # substitui MODE_STOPLEVEL
    tf_default_s: int = 900           # TF "do gráfico" p/ RSI (15m default)
    trailing_mode: Literal["off", "compat", "corrected"] = "off"
    point_value: Decimal | None = None  # override por contrato; None = tick_size
