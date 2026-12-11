"""Cliente REST público Gate.io Futures API v4 (settle=usdt).

Apenas endpoints públicos de dados — modo PAPER não chama endpoints privados.
Docs: https://www.gate.com/docs/developers/apiv4/
"""
from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any

import httpx

from app.core.config import get_settings
from app.exchange.contracts import ContractSpec

log = logging.getLogger(__name__)


class GateRestClient:
    def __init__(self, base_url: str | None = None, settle: str | None = None, timeout: float = 15.0):
        s = get_settings()
        self.base = (base_url or s.gate_rest_base).rstrip("/")
        self.settle = settle or s.gate_settle
        self._client = httpx.Client(timeout=timeout, headers={"Accept": "application/json"})

    def close(self) -> None:
        self._client.close()

    def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        url = f"{self.base}{path}"
        resp = self._client.get(url, params=params)
        resp.raise_for_status()
        return resp.json()

    # ---------------- dados públicos ----------------

    def list_contracts(self) -> list[dict]:
        return self._get(f"/futures/{self.settle}/contracts")

    def get_contract(self, symbol: str) -> dict:
        return self._get(f"/futures/{self.settle}/contracts/{symbol}")

    def tickers(self, contract: str | None = None) -> list[dict]:
        params = {"contract": contract} if contract else None
        return self._get(f"/futures/{self.settle}/tickers", params)

    def order_book(self, contract: str, limit: int = 10) -> dict:
        return self._get(
            f"/futures/{self.settle}/order_book",
            params={"contract": contract, "limit": limit, "with_id": "true"},
        )

    def candlesticks(self, contract: str, interval: str = "15m", limit: int = 200,
                     from_ts: int | None = None, to_ts: int | None = None) -> list[dict]:
        params: dict[str, Any] = {"contract": contract, "interval": interval, "limit": limit}
        if from_ts:
            params["from"] = from_ts
        if to_ts:
            params["to"] = to_ts
        return self._get(f"/futures/{self.settle}/candlesticks", params)

    def funding_rate_history(self, contract: str, limit: int = 30) -> list[dict]:
        return self._get(
            f"/futures/{self.settle}/funding_rate",
            params={"contract": contract, "limit": limit},
        )

    # ---------------- mapeamento ----------------

    @staticmethod
    def to_contract_spec(raw: dict) -> ContractSpec:
        def dec(key: str, default: str = "0") -> Decimal:
            v = raw.get(key)
            if v in (None, ""):
                return Decimal(default)
            return Decimal(str(v))

        return ContractSpec(
            symbol=raw["name"],
            underlying=raw.get("underlying") or raw["name"].split("_")[0],
            tick_size=dec("order_price_round", "0.0001"),
            quanto_multiplier=dec("quanto_multiplier", "1"),
            order_size_min=int(raw.get("order_size_min") or 1),
            order_size_max=int(raw["order_size_max"]) if raw.get("order_size_max") else None,
            leverage_max=int(float(raw["leverage_max"])) if raw.get("leverage_max") else None,
            maint_margin_rate=dec("maintenance_rate", "0.005"),
            funding_interval_s=int(raw.get("funding_interval") or 28800),
            tradeable=not bool(raw.get("in_delisting")),
            enable_trading=bool(raw.get("enable_trading", True)),
        )
