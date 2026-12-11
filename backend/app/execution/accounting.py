"""Contabilidade — ledger é a única fonte de verdade do balance.

Regras (plano.md §6/§8):
- Toda movimentação financeira é uma linha no ledger com `balance_after`.
- Lucro realizado ≠ equity. Equity = balance + PnL flutuante.
- Mudanças de saldo virtual só ocorrem via DEPOSIT/RESET explícitos.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Ledger, LedgerKind


def get_balance(session: Session, bot_id: int) -> Decimal:
    """Balance = saldo inicial + Σ ledger. Fallback para INITIAL_VIRTUAL_BALANCE."""
    last = session.execute(
        select(Ledger.balance_after)
        .where(Ledger.bot_id == bot_id)
        .order_by(Ledger.id.desc())
        .limit(1)
    ).scalar_one_or_none()
    if last is not None:
        return Decimal(str(last))
    return Decimal(str(get_settings().initial_virtual_balance))


def record(
    session: Session,
    bot_id: int,
    kind: LedgerKind | str,
    amount: Decimal,
    ref_type: str | None = None,
    ref_id: str | None = None,
    note: str | None = None,
    ts: datetime | None = None,
) -> Ledger:
    kind_v = kind.value if isinstance(kind, LedgerKind) else kind
    # base do novo saldo = último balance_after (0 se ledger vazio — a linha
    # DEPOSIT inicial é que define o capital, não o fallback de get_balance)
    last = session.execute(
        select(Ledger.balance_after)
        .where(Ledger.bot_id == bot_id)
        .order_by(Ledger.id.desc())
        .limit(1)
    ).scalar_one_or_none()
    balance = Decimal(str(last)) if last is not None else Decimal(0)
    balance = balance + amount
    row = Ledger(
        bot_id=bot_id,
        ts=ts or datetime.now(timezone.utc),
        kind=kind_v,
        amount=amount,
        balance_after=balance,
        ref_type=ref_type,
        ref_id=ref_id,
        note=note,
    )
    session.add(row)
    session.flush()
    return row


def realized_today(session: Session, bot_id: int, now: datetime | None = None) -> Decimal:
    """Resultado realizado do dia (UTC): pnl + taxas + funding.

    Usado pelo limite de perda diária — soma dos efeitos líquidos em caixa.
    """
    now = now or datetime.now(timezone.utc).replace(tzinfo=None)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    total = session.execute(
        select(func.coalesce(func.sum(Ledger.amount), 0))
        .where(
            Ledger.bot_id == bot_id,
            Ledger.ts >= start,
            Ledger.kind.in_([
                LedgerKind.REALIZED_PNL.value,
                LedgerKind.FEE.value,
                LedgerKind.FUNDING.value,
            ])
        )
    ).scalar_one()
    return Decimal(str(total))
