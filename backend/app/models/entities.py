"""Modelos SQLAlchemy 2 — persistência integral do estado (plano.md §10).

Convenções:
- Dinheiro e quantidades usam DEC — nunca float binário.
- Timestamps em UTC com timezone.
- Enums como string para legibilidade e migrações simples.
"""
from __future__ import annotations

import enum
from decimal import Decimal
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from app.database.base import Base


def utcnow() -> datetime:
    """UTC naive — SQLite não persiste tz; manter tudo naive evita misturas."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class DecimalType(TypeDecorator):
    """Decimal persistido como TEXT — contabilidade nunca passa por float
    binário (spec §10). SQLite faz coerção numérica correta em SUM/AVG;
    evitar MAX/ORDER BY direto nessas colunas (usar Python)."""
    impl = String(44)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        from decimal import Decimal
        return str(Decimal(str(value)))

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        from decimal import Decimal
        return Decimal(value)


DEC = DecimalType


class BotStatus(str, enum.Enum):
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"


class Side(str, enum.Enum):
    LONG = "long"   # OP_BUY / posição comprada
    SHORT = "short"  # OP_SELL / posição vendida


class OrderKind(str, enum.Enum):
    STOP_ENTRY = "stop_entry"   # BUYSTOP/SELLSTOP virtual
    MARKET = "market"


class OrderStatus(str, enum.Enum):
    PENDING = "pending"       # pendente virtual aguardando trigger
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class EntryStatus(str, enum.Enum):
    OPEN = "open"
    CLOSED = "closed"
    LIQUIDATED = "liquidated"


class BasketStatus(str, enum.Enum):
    OPEN = "open"
    CLOSED = "closed"


class CloseReason(str, enum.Enum):
    BASKET_TARGET = "basket_target"          # lucro por direção
    COMBINED_TARGET = "combined_target"      # lucro combinado 2 direções
    DIRECTION_STOP_LOSS = "direction_stop_loss"
    INDIVIDUAL_STOP = "individual_stop"      # SL/TP/trailing individual
    LIQUIDATION = "liquidation"
    MANUAL = "manual"


class LedgerKind(str, enum.Enum):
    DEPOSIT = "deposit"                # movimento explícito de capital
    RESET = "reset"                    # reinicialização de experimento
    REALIZED_PNL = "realized_pnl"
    FEE = "fee"
    FUNDING = "funding"
    ADJUSTMENT = "adjustment"


class Bot(Base):
    __tablename__ = "bots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(64), unique=True)
    strategy_type: Mapped[str] = mapped_column(String(64), default="thanos")
    status: Mapped[str] = mapped_column(String(16), default=BotStatus.STOPPED.value)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    configs: Mapped[list["StrategyConfig"]] = relationship(back_populates="bot")


class StrategyConfig(Base):
    """Configuração versionada e auditada — nunca alterada in-place."""

    __tablename__ = "strategy_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bot_id: Mapped[int] = mapped_column(ForeignKey("bots.id"))
    version: Mapped[int] = mapped_column(Integer)
    params: Mapped[dict] = mapped_column(JSON)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    created_by: Mapped[str] = mapped_column(String(64), default="system")
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    bot: Mapped[Bot] = relationship(back_populates="configs")


class Contract(Base):
    __tablename__ = "contracts"

    symbol: Mapped[str] = mapped_column(String(32), primary_key=True)  # ex. BTC_USDT
    name: Mapped[str] = mapped_column(String(64), default="")
    underlying: Mapped[str] = mapped_column(String(32), default="")
    tick_size: Mapped[Decimal] = mapped_column(DEC)
    quanto_multiplier: Mapped[Decimal] = mapped_column(DEC)
    order_size_min: Mapped[int] = mapped_column(Integer, default=1)
    order_size_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    order_price_round: Mapped[Decimal | None] = mapped_column(DEC, nullable=True)
    leverage_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    maint_margin_rate: Mapped[Decimal | None] = mapped_column(DEC, nullable=True)
    funding_interval_s: Mapped[int] = mapped_column(Integer, default=28800)
    in_delisting: Mapped[bool] = mapped_column(Boolean, default=False)
    tradeable: Mapped[bool] = mapped_column(Boolean, default=True)
    enable_trading: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MarketTick(Base):
    """Último book ticker conhecido por contrato (snapshot, não histórico)."""

    __tablename__ = "market_ticks"

    symbol: Mapped[str] = mapped_column(String(32), ForeignKey("contracts.symbol"), primary_key=True)
    bid: Mapped[Decimal] = mapped_column(DEC)
    ask: Mapped[Decimal] = mapped_column(DEC)
    last: Mapped[Decimal | None] = mapped_column(DEC, nullable=True)
    volume_24h: Mapped[Decimal | None] = mapped_column(DEC, nullable=True)
    funding_rate: Mapped[Decimal | None] = mapped_column(DEC, nullable=True)
    mark_price: Mapped[Decimal | None] = mapped_column(DEC, nullable=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Candle(Base):
    __tablename__ = "candles"

    symbol: Mapped[str] = mapped_column(String(32), primary_key=True)
    timeframe_s: Mapped[int] = mapped_column(Integer, primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    open: Mapped[Decimal] = mapped_column(DEC)
    high: Mapped[Decimal] = mapped_column(DEC)
    low: Mapped[Decimal] = mapped_column(DEC)
    close: Mapped[Decimal] = mapped_column(DEC)
    volume: Mapped[Decimal | None] = mapped_column(DEC, nullable=True)


class ScannerResult(Base):
    __tablename__ = "scanner_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    score: Mapped[Decimal] = mapped_column(DEC)
    eligible: Mapped[bool] = mapped_column(Boolean)
    reasons: Mapped[list] = mapped_column(JSON, default=list)
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)


Index("ix_scanner_symbol_ts", ScannerResult.symbol, ScannerResult.ts)


class Signal(Base):
    __tablename__ = "signals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bot_id: Mapped[int] = mapped_column(ForeignKey("bots.id"), index=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    kind: Mapped[str] = mapped_column(String(64))   # ex. place_buystop, move_buystop, close_basket
    direction: Mapped[str | None] = mapped_column(String(8), nullable=True)
    payload: Mapped[dict] = mapped_column(JSON, default=dict)


class Order(Base):
    """Ordem virtual — pendente STOP, execução a mercado ou rejeição."""

    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bot_id: Mapped[int] = mapped_column(ForeignKey("bots.id"), index=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    basket_id: Mapped[int | None] = mapped_column(ForeignKey("baskets.id"), nullable=True)
    side: Mapped[str] = mapped_column(String(8))          # long/short (direção da posição resultante)
    kind: Mapped[str] = mapped_column(String(16))          # stop_entry/market
    status: Mapped[str] = mapped_column(String(16), default=OrderStatus.PENDING.value)
    trigger_price: Mapped[Decimal | None] = mapped_column(DEC, nullable=True)
    size_contracts: Mapped[int] = mapped_column(Integer)
    fill_price: Mapped[Decimal | None] = mapped_column(DEC, nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    reject_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    filled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Basket(Base):
    """Agrupa as entradas de uma direção num contrato (a 'cesta' do grid)."""

    __tablename__ = "baskets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bot_id: Mapped[int] = mapped_column(ForeignKey("bots.id"), index=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    direction: Mapped[str] = mapped_column(String(8))     # long/short
    status: Mapped[str] = mapped_column(String(16), default=BasketStatus.OPEN.value)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    close_reason: Mapped[str | None] = mapped_column(String(32), nullable=True)
    realized_pnl: Mapped[Decimal] = mapped_column(DEC, default=0)

    entries: Mapped[list["Entry"]] = relationship(back_populates="basket")


class Entry(Base):
    """Entrada individual — unidade de trailing/fechamento corrigido (spec §4)."""

    __tablename__ = "entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bot_id: Mapped[int] = mapped_column(ForeignKey("bots.id"), index=True)
    basket_id: Mapped[int] = mapped_column(ForeignKey("baskets.id"), index=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    direction: Mapped[str] = mapped_column(String(8))
    qty_original: Mapped[int] = mapped_column(Integer)
    qty_remaining: Mapped[int] = mapped_column(Integer)
    entry_price: Mapped[Decimal] = mapped_column(DEC)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    stop_loss: Mapped[Decimal | None] = mapped_column(DEC, nullable=True)
    take_profit: Mapped[Decimal | None] = mapped_column(DEC, nullable=True)
    trailing_state: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default=EntryStatus.OPEN.value)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    close_price: Mapped[Decimal | None] = mapped_column(DEC, nullable=True)
    close_reason: Mapped[str | None] = mapped_column(String(32), nullable=True)
    realized_pnl: Mapped[Decimal] = mapped_column(DEC, default=0)
    margin_allocated: Mapped[Decimal] = mapped_column(DEC, default=0)
    origin_order_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    basket: Mapped[Basket] = relationship(back_populates="entries")


class EntryStopHistory(Base):
    """Histórico de modificações de SL/TP por entrada (spec §4)."""

    __tablename__ = "entry_stop_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entry_id: Mapped[int] = mapped_column(ForeignKey("entries.id"), index=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    old_sl: Mapped[Decimal | None] = mapped_column(DEC, nullable=True)
    new_sl: Mapped[Decimal | None] = mapped_column(DEC, nullable=True)
    old_tp: Mapped[Decimal | None] = mapped_column(DEC, nullable=True)
    new_tp: Mapped[Decimal | None] = mapped_column(DEC, nullable=True)
    reason: Mapped[str] = mapped_column(String(64))


class Ledger(Base):
    """Movimentações financeiras — fonte única de verdade do balance."""

    __tablename__ = "ledger"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bot_id: Mapped[int] = mapped_column(ForeignKey("bots.id"), index=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    kind: Mapped[str] = mapped_column(String(32))
    amount: Mapped[Decimal] = mapped_column(DEC)             # assinado
    balance_after: Mapped[Decimal] = mapped_column(DEC)
    ref_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    ref_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)


class FundingEvent(Base):
    __tablename__ = "funding_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bot_id: Mapped[int] = mapped_column(ForeignKey("bots.id"), index=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    rate: Mapped[Decimal] = mapped_column(DEC)
    notional: Mapped[Decimal] = mapped_column(DEC)
    amount: Mapped[Decimal] = mapped_column(DEC)             # assinado (custo −, crédito +)
    ledger_id: Mapped[int | None] = mapped_column(Integer, nullable=True)


class EquityHistory(Base):
    __tablename__ = "equity_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bot_id: Mapped[int] = mapped_column(ForeignKey("bots.id"), index=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    balance: Mapped[Decimal] = mapped_column(DEC)
    equity: Mapped[Decimal] = mapped_column(DEC)
    margin_used: Mapped[Decimal] = mapped_column(DEC)
    free_margin: Mapped[Decimal] = mapped_column(DEC)
    exposure: Mapped[Decimal] = mapped_column(DEC)
    unrealized_pnl: Mapped[Decimal] = mapped_column(DEC)
    drawdown: Mapped[Decimal] = mapped_column(DEC)


class AssetStats(Base):
    """Estatísticas incrementais por contrato (Tela 4)."""

    __tablename__ = "asset_stats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bot_id: Mapped[int] = mapped_column(ForeignKey("bots.id"))
    symbol: Mapped[str] = mapped_column(String(32))
    trades: Mapped[int] = mapped_column(Integer, default=0)
    wins: Mapped[int] = mapped_column(Integer, default=0)
    losses: Mapped[int] = mapped_column(Integer, default=0)
    realized_pnl: Mapped[Decimal] = mapped_column(DEC, default=0)
    costs: Mapped[Decimal] = mapped_column(DEC, default=0)
    max_drawdown: Mapped[Decimal] = mapped_column(DEC, default=0)
    max_margin: Mapped[Decimal] = mapped_column(DEC, default=0)
    max_loss_streak: Mapped[int] = mapped_column(Integer, default=0)
    cur_loss_streak: Mapped[int] = mapped_column(Integer, default=0)
    total_duration_s: Mapped[int] = mapped_column(Integer, default=0)

    __table_args__ = (
        Index("uq_asset_stats_bot_symbol", "bot_id", "symbol", unique=True),
    )


class RiskEvent(Base):
    __tablename__ = "risk_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bot_id: Mapped[int] = mapped_column(ForeignKey("bots.id"), index=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    kind: Mapped[str] = mapped_column(String(64))          # margin_rejected, daily_loss, ...
    details: Mapped[dict] = mapped_column(JSON, default=dict)


class ExecLog(Base):
    __tablename__ = "exec_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    level: Mapped[str] = mapped_column(String(8))
    source: Mapped[str] = mapped_column(String(64))
    bot_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    message: Mapped[str] = mapped_column(Text)
    context: Mapped[dict] = mapped_column(JSON, default=dict)


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    actor: Mapped[str] = mapped_column(String(64), default="system")
    entity: Mapped[str] = mapped_column(String(64))
    entity_id: Mapped[str] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(32))
    diff: Mapped[dict] = mapped_column(JSON, default=dict)


class BotState(Base):
    """Estado operacional chave-valor por bot (perda diária, locks, etc.)."""

    __tablename__ = "bot_state"

    bot_id: Mapped[int] = mapped_column(ForeignKey("bots.id"), primary_key=True)
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
