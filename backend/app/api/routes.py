"""Rotas REST — alimentam as 6 telas do dashboard (spec §11)."""
from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_session
from app.execution import accounting
from app.models import (
    AssetStats, AuditLog, Bot, BotStatus, Entry, EntryStatus, EquityHistory,
    ExecLog, LedgerKind, MarketTick, Order, OrderStatus, RiskEvent,
    ScannerResult, StrategyConfig,
)
from app.schemas import api as sch
from app.strategies.thanos.config import ThanosParams

router = APIRouter(prefix="/api")


def _bot_id(session: Session) -> int:
    bot = session.execute(select(Bot).where(Bot.strategy_type == "thanos")).scalar_one_or_none()
    if bot is None:
        raise HTTPException(404, "bot não inicializado")
    return bot.id


@router.get("/overview")
def overview(request: Request, session: Session = Depends(get_session)) -> sch.OverviewOut:
    engine = getattr(request.app.state, "engine", None)
    bot_id = _bot_id(session)
    bot = session.get(Bot, bot_id)
    balance = accounting.get_balance(session, bot_id)
    if engine:
        state = engine.broker.portfolio_state(session, bot_id)
        dd = engine.risk.current_drawdown(bot_id, state.equity)
        margin_used, free_margin = state.margin_used, state.free_margin
        equity, unreal, exposure = state.equity, state.unrealized_pnl, state.exposure
        assets = sorted(state.open_assets)
    else:
        equity, unreal = balance, Decimal(0)
        dd = margin_used = free_margin = exposure = Decimal(0)
        assets = []
    counts = session.execute(
        select(Entry.direction, func.count())
        .where(Entry.bot_id == bot_id, Entry.status == EntryStatus.OPEN.value)
        .group_by(Entry.direction)
    ).all()
    cd = {d: c for d, c in counts}
    pendings = session.execute(
        select(func.count()).select_from(Order).where(
            Order.bot_id == bot_id, Order.status == OrderStatus.PENDING.value)
    ).scalar_one()
    realized = session.execute(
        select(func.coalesce(func.sum(Entry.realized_pnl), 0)).where(Entry.bot_id == bot_id)
    ).scalar_one()
    last_tick = session.execute(select(func.max(MarketTick.received_at))).scalar_one()
    s = get_settings()
    return sch.OverviewOut(
        bot_status=bot.status, trading_mode=s.trading_mode,
        balance=balance, equity=equity, realized_pnl=Decimal(str(realized)),
        unrealized_pnl=unreal, net_result=Decimal(str(realized)) + unreal,
        drawdown=dd, margin_used=margin_used, free_margin=free_margin,
        exposure=exposure,
        open_entries=cd.get("long", 0) + cd.get("short", 0),
        long_entries=cd.get("long", 0), short_entries=cd.get("short", 0),
        pending_orders=pendings, assets=assets, last_market_update=last_tick,
    )


@router.get("/equity/history", response_model=list[sch.EquityPoint])
def equity_history(limit: int = 500, session: Session = Depends(get_session)):
    bot_id = _bot_id(session)
    rows = session.execute(
        select(EquityHistory).where(EquityHistory.bot_id == bot_id)
        .order_by(EquityHistory.ts.desc()).limit(limit)
    ).scalars()
    return [
        sch.EquityPoint(ts=r.ts, balance=r.balance, equity=r.equity,
                        margin_used=r.margin_used, drawdown=r.drawdown)
        for r in reversed(list(rows))
    ]


@router.get("/scanner", response_model=list[sch.ScannerOut])
def scanner_latest(session: Session = Depends(get_session)):
    latest = session.execute(
        select(ScannerResult.symbol, func.max(ScannerResult.ts)).group_by(ScannerResult.symbol)
    ).all()
    out = []
    for sym, ts in latest:
        row = session.execute(
            select(ScannerResult).where(ScannerResult.symbol == sym, ScannerResult.ts == ts)
            .order_by(ScannerResult.id.desc()).limit(1)
        ).scalar_one_or_none()
        if row:
            out.append(row)
    out.sort(key=lambda r: r.score, reverse=True)
    return out


@router.get("/operations")
def operations(session: Session = Depends(get_session)):
    bot_id = _bot_id(session)
    pendings = session.execute(
        select(Order).where(Order.bot_id == bot_id, Order.status == OrderStatus.PENDING.value)
        .order_by(Order.id.desc())
    ).scalars()
    open_e = session.execute(
        select(Entry).where(Entry.bot_id == bot_id, Entry.status == EntryStatus.OPEN.value)
        .order_by(Entry.id.desc())
    ).scalars()
    closed = session.execute(
        select(Entry).where(Entry.bot_id == bot_id, Entry.status != EntryStatus.OPEN.value)
        .order_by(Entry.id.desc()).limit(200)
    ).scalars()
    return {
        "pending_orders": [sch.OrderOut.model_validate(o) for o in pendings],
        "open_entries": [sch.EntryOut.model_validate(e) for e in open_e],
        "history": [sch.EntryOut.model_validate(e) for e in closed],
    }


@router.get("/performance", response_model=list[sch.AssetStatsOut])
def performance(session: Session = Depends(get_session)):
    bot_id = _bot_id(session)
    return session.execute(
        select(AssetStats).where(AssetStats.bot_id == bot_id)
    ).scalars().all()


@router.get("/config")
def get_config(session: Session = Depends(get_session)):
    bot_id = _bot_id(session)
    cfg = session.execute(
        select(StrategyConfig).where(StrategyConfig.bot_id == bot_id,
                                     StrategyConfig.active.is_(True))
        .order_by(StrategyConfig.version.desc())
    ).scalar_one()
    return {"version": cfg.version, "params": cfg.params, "created_at": cfg.created_at}


@router.put("/config")
def put_config(body: sch.ConfigIn, request: Request, session: Session = Depends(get_session)):
    bot_id = _bot_id(session)
    try:
        params = ThanosParams(**body.params)
    except Exception as exc:
        raise HTTPException(422, f"parâmetros inválidos: {exc}")
    cur = session.execute(
        select(StrategyConfig).where(StrategyConfig.bot_id == bot_id,
                                     StrategyConfig.active.is_(True))
        .order_by(StrategyConfig.version.desc())
    ).scalar_one()
    cur.active = False
    new = StrategyConfig(bot_id=bot_id, version=cur.version + 1,
                         params=params.model_dump(mode="json"), active=True,
                         created_by="api", note=body.note)
    session.add(new)
    session.add(AuditLog(actor="api", entity="strategy_config",
                         entity_id=str(bot_id), action="new_version",
                         diff={"from": cur.version, "to": new.version}))
    session.commit()
    engine = getattr(request.app.state, "engine", None)
    if engine:
        from app.exchange.contracts import ConversionPolicy
        from app.strategies.thanos.strategy import ThanosStrategy
        engine.params = params
        engine.strategy = ThanosStrategy(params, ConversionPolicy())
    return {"version": new.version}


@router.get("/logs")
def logs(limit: int = 200, session: Session = Depends(get_session)):
    exec_logs = session.execute(
        select(ExecLog).order_by(ExecLog.id.desc()).limit(limit)
    ).scalars()
    risk = session.execute(
        select(RiskEvent).order_by(RiskEvent.id.desc()).limit(50)
    ).scalars()
    return {
        "logs": [sch.LogOut.model_validate(r) for r in exec_logs],
        "risk_events": [
            {"ts": r.ts, "kind": r.kind, "details": r.details} for r in risk
        ],
    }


@router.post("/control/{action}")
def control(action: str, request: Request, session: Session = Depends(get_session)):
    if action not in ("start", "pause", "stop"):
        raise HTTPException(400, "ação inválida")
    bot_id = _bot_id(session)
    bot = session.get(Bot, bot_id)
    bot.status = {
        "start": BotStatus.RUNNING.value,
        "pause": BotStatus.PAUSED.value,
        "stop": BotStatus.STOPPED.value,
    }[action]
    session.commit()
    engine = getattr(request.app.state, "engine", None)
    if engine:
        engine.bot_id = bot_id if action != "stop" else None
    return {"status": bot.status}


@router.get("/stream")
async def stream(request: Request):
    """SSE — estado do bot a cada 1s (Tela 6 / tempo real)."""
    async def gen():
        while True:
            if await request.is_disconnected():
                break
            session = next(get_session())
            try:
                bot_id = _bot_id(session)
                bot = session.get(Bot, bot_id)
                payload = json.dumps({
                    "ts": datetime.now(timezone.utc).isoformat(),
                    "status": bot.status if bot else "unknown",
                })
                yield f"event: state\ndata: {payload}\n\n"
            finally:
                session.close()
            await asyncio.sleep(1)
    return StreamingResponse(gen(), media_type="text/event-stream")
