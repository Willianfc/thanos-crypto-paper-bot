"""THANOS CRYPTO — aplicação FastAPI.

ENGINE_ENABLED=true (default) sobe o motor de trading junto com a API.
Em modo PAPER nenhum endpoint privado da Gate.io é utilizado.
"""
from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.base import Base
from app.database.session import engine as db_engine

configure_logging()
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(db_engine)  # fallback quando alembic não rodou
    trading_engine = None
    if os.getenv("ENGINE_ENABLED", "true").lower() == "true":
        from app.services.engine import TradingEngine
        trading_engine = TradingEngine(settings)
        try:
            trading_engine.bootstrap()
            trading_engine.universe = trading_engine.choose_universe()
            if trading_engine.universe:
                trading_engine.ws.subscribe(trading_engine.universe)
            await trading_engine.start()
            app.state.engine = trading_engine
        except Exception:  # noqa: BLE001 — API sobe mesmo sem engine
            import logging
            logging.getLogger(__name__).exception("engine falhou ao iniciar")
            app.state.engine = None
    yield
    if trading_engine:
        await trading_engine.stop()


app = FastAPI(title="THANOS CRYPTO", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok", "mode": settings.trading_mode}
