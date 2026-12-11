"""Gestão de risco — validação obrigatória antes de qualquer ordem (spec §3.3/§6).

Semântica explícita dos limites:
- Limite de perda diária e limite de drawdown: **bloqueiam novas entradas**
  (não fecham posições existentes). Configurável via `drawdown_action`.
- Margem comprometida / por ativo / nº de ativos: rejeitam a ordem.
- Liquidação simulada: executada pelo broker, independente deste módulo.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.exchange.contracts import ContractSpec
from app.execution import accounting
from app.execution.portfolio import PortfolioState
from app.models import RiskEvent


@dataclass
class RiskDecision:
    allowed: bool
    reason: str | None = None


class RiskManager:
    def __init__(self, settings: Settings | None = None):
        self.s = settings or get_settings()
        self.drawdown_action = "block_entries"  # ou "close_all" — documentado em RISK_MANAGEMENT.md
        self._peak_equity: dict[int, Decimal] = {}
        self._daily_blocked: dict[int, datetime] = {}

    # ---------- consultas ----------

    def current_drawdown(self, bot_id: int, equity: Decimal) -> Decimal:
        peak = self._peak_equity.setdefault(bot_id, equity)
        if equity > peak:
            self._peak_equity[bot_id] = peak = equity
        return peak - equity

    def check_order(
        self,
        session: Session,
        bot_id: int,
        spec: ContractSpec,
        price: Decimal,
        size_contracts: int,
        state: PortfolioState,
    ) -> RiskDecision:
        s = self.s
        if size_contracts < spec.order_size_min:
            return RiskDecision(False, f"size {size_contracts} < min {spec.order_size_min}")
        if spec.order_size_max and size_contracts > spec.order_size_max:
            return RiskDecision(False, f"size {size_contracts} > max {spec.order_size_max}")

        required_margin = spec.margin_initial(price, size_contracts, s.leverage)

        if spec.symbol not in state.open_assets and len(state.open_assets) >= s.risk_max_simultaneous_assets:
            return RiskDecision(False, f"max ativos simultâneos ({s.risk_max_simultaneous_assets})")

        asset_margin = self._asset_margin(session, bot_id, spec.symbol)
        if asset_margin + required_margin > s.risk_max_margin_per_asset:
            return RiskDecision(False, f"margem por ativo {s.risk_max_margin_per_asset} excedida")

        if state.margin_used + required_margin > s.risk_max_committed_margin:
            return RiskDecision(False, f"margem comprometida máx {s.risk_max_committed_margin}")

        if required_margin > state.free_margin - s.risk_margin_reserve:
            return RiskDecision(False, "margem livre insuficiente p/ reserva")

        if self._blocked_daily(session, bot_id):
            return RiskDecision(False, "limite de perda diária atingido")

        dd = self.current_drawdown(bot_id, state.equity)
        if dd >= s.risk_drawdown_limit:
            return RiskDecision(False, f"drawdown {dd} ≥ limite {s.risk_drawdown_limit}")

        return RiskDecision(True)

    # ---------- eventos ----------

    def log_reject(self, session: Session, bot_id: int, kind: str, details: dict) -> None:
        session.add(RiskEvent(bot_id=bot_id, kind=kind, details=details))

    def _asset_margin(self, session: Session, bot_id: int, symbol: str) -> Decimal:
        from app.models import Entry, EntryStatus
        from sqlalchemy import func, select
        total = session.execute(
            select(func.coalesce(func.sum(Entry.margin_allocated), 0)).where(
                Entry.bot_id == bot_id,
                Entry.symbol == symbol,
                Entry.status == EntryStatus.OPEN.value,
            )
        ).scalar_one()
        return Decimal(str(total))

    def _blocked_daily(self, session: Session, bot_id: int) -> bool:
        now = datetime.now(timezone.utc)
        blocked_at = self._daily_blocked.get(bot_id)
        if blocked_at and blocked_at.date() == now.date():
            return True
        realized = accounting.realized_today(session, bot_id, now)
        if realized <= -self.s.risk_daily_loss_limit:
            self._daily_blocked[bot_id] = now
            session.add(RiskEvent(
                bot_id=bot_id,
                kind="daily_loss_limit",
                details={"realized_today": str(realized), "limit": str(self.s.risk_daily_loss_limit)},
            ))
            return True
        return False
