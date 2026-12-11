"""Schemas Pydantic das respostas da API."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class OverviewOut(BaseModel):
    bot_status: str
    trading_mode: str
    balance: Decimal
    equity: Decimal
    realized_pnl: Decimal
    unrealized_pnl: Decimal
    net_result: Decimal
    drawdown: Decimal
    margin_used: Decimal
    free_margin: Decimal
    exposure: Decimal
    open_entries: int
    long_entries: int
    short_entries: int
    pending_orders: int
    assets: list[str]
    last_market_update: datetime | None


class EntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    symbol: str
    direction: str
    qty_original: int
    qty_remaining: int
    entry_price: Decimal
    stop_loss: Decimal | None
    take_profit: Decimal | None
    status: str
    opened_at: datetime
    closed_at: datetime | None
    close_price: Decimal | None
    close_reason: str | None
    realized_pnl: Decimal
    margin_allocated: Decimal
    basket_id: int


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    symbol: str
    side: str
    kind: str
    status: str
    trigger_price: Decimal | None
    size_contracts: int
    fill_price: Decimal | None
    created_at: datetime
    filled_at: datetime | None
    reject_reason: str | None


class ScannerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    symbol: str
    ts: datetime
    score: Decimal
    eligible: bool
    reasons: list
    metrics: dict


class EquityPoint(BaseModel):
    ts: datetime
    balance: Decimal
    equity: Decimal
    margin_used: Decimal
    drawdown: Decimal


class AssetStatsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    symbol: str
    trades: int
    wins: int
    losses: int
    realized_pnl: Decimal
    costs: Decimal
    max_drawdown: Decimal
    max_margin: Decimal
    max_loss_streak: int
    total_duration_s: int


class LogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ts: datetime
    level: str
    source: str
    message: str
    context: dict


class ConfigIn(BaseModel):
    params: dict
    note: str | None = None
