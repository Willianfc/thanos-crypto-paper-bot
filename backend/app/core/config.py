from __future__ import annotations

from decimal import Decimal
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- segurança: nesta fase SEMPRE paper ---
    trading_mode: str = "PAPER"
    enable_live_trading: bool = False

    initial_virtual_balance: Decimal = Decimal("100")
    leverage: int = 2

    # limites de risco (USDT)
    risk_max_committed_margin: Decimal = Decimal("60")
    risk_margin_reserve: Decimal = Decimal("40")
    risk_max_margin_per_asset: Decimal = Decimal("20")
    risk_max_simultaneous_assets: int = 3
    risk_daily_loss_limit: Decimal = Decimal("3")
    risk_drawdown_limit: Decimal = Decimal("15")

    maker_fee_rate: Decimal = Decimal("0.0002")
    taker_fee_rate: Decimal = Decimal("0.0005")
    slippage_ticks: Decimal = Decimal("1")

    gate_rest_base: str = "https://api.gateio.ws/api/v4"
    gate_ws_url: str = "wss://fx-ws.gateio.ws/v4/ws/usdt"
    gate_settle: str = "usdt"

    database_url: str = "sqlite:///./thanos_crypto.db"

    engine_tick_ms: int = 250
    equity_sample_seconds: int = 30
    scanner_interval_seconds: int = 300
    market_data_stale_ms: int = 3000

    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:5173"

    @property
    def paper_only(self) -> bool:
        return self.trading_mode.upper() == "PAPER" and not self.enable_live_trading

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
