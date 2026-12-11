"""Scanner de ativos — avalia contratos e persiste resultados.

Independente do motor Thanos: produz candidatos; a decisão de operar é da
estratégia + risk manager. NUNCA fecha posição por queda de score (spec §7).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Callable, Sequence

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.exchange.contracts import ContractSpec
from app.exchange.market_data import MarketDataCache
from app.models import MarketTick, ScannerResult
from app.scanner import filters, scoring
from app.scanner.filters import FilterResult

log = logging.getLogger(__name__)

CandleProvider = Callable[[str, int, int], Sequence]


@dataclass
class ScannerConfig:
    max_spread_pct: Decimal = Decimal("0.1")     # 0.1%
    min_volume_24h: Decimal = Decimal("500000")  # USDT
    vol_min_pct: Decimal = Decimal("0.5")
    vol_max_pct: Decimal = Decimal("15")
    liq_ref_max: Decimal = Decimal("1000000000")
    min_score: Decimal = Decimal("40")
    candle_tf_s: int = 900
    candle_count: int = 96
    max_tick_age_s: int = 300                     # scanner ≠ execução (3s)
    manual_include: list[str] | None = None
    manual_exclude: list[str] | None = None


@dataclass
class AssetEvaluation:
    symbol: str
    score: Decimal
    eligible: bool
    reasons: list[str]
    metrics: dict


def evaluate_symbol(
    symbol: str,
    spec: ContractSpec | None,
    cache: MarketDataCache,
    tick_row: MarketTick | None,
    candles: Sequence,
    cfg: ScannerConfig,
    settings: Settings | None = None,
) -> AssetEvaluation:
    s = settings or get_settings()
    reasons: list[str] = []
    metrics: dict = {}

    def fail(r: FilterResult) -> bool:
        if not r.passed:
            reasons.append(r.reason or "rejeitado")
            return True
        return False

    if spec is None:
        return AssetEvaluation(symbol, Decimal(0), False, ["contrato_desconhecido"], metrics)
    if fail(filters.f_tradeable(spec.enable_trading, not spec.tradeable)):
        return AssetEvaluation(symbol, Decimal(0), False, reasons, metrics)

    # frescura do scanner = idade do tick persistido (não a janela de execução)
    quote = cache.get(symbol)
    age_ok = False
    if quote and cache.is_fresh(symbol):
        age_ok = True
    elif tick_row and tick_row.received_at:
        age_s = (datetime.now(timezone.utc).replace(tzinfo=None) - tick_row.received_at).total_seconds()
        age_ok = age_s <= cfg.max_tick_age_s
    if fail(filters.f_stale(age_ok)):
        return AssetEvaluation(symbol, Decimal(0), False, reasons, metrics)

    bid = ask = None
    if quote:
        bid, ask = quote.bid, quote.ask
    elif tick_row:
        bid = Decimal(str(tick_row.bid)) if tick_row.bid else None
        ask = Decimal(str(tick_row.ask)) if tick_row.ask else None
    mid = (bid + ask) / 2 if bid and ask else None
    spread = (ask - bid) if (bid and ask) else None
    spread_pct = (spread / mid * 100) if (spread and mid) else None
    metrics["spread_pct"] = str(spread_pct) if spread_pct is not None else None

    volume = Decimal(str(tick_row.volume_24h)) if tick_row and tick_row.volume_24h else None
    funding = Decimal(str(tick_row.funding_rate)) if tick_row and tick_row.funding_rate is not None else None
    metrics["volume_24h"] = str(volume) if volume else None
    metrics["funding_rate"] = str(funding) if funding is not None else None

    closes = [Decimal(str(c.close if hasattr(c, "close") else c[4])) for c in candles]
    vol_pct = None
    if len(closes) >= 2 and closes[0]:
        vol_pct = (max(closes) - min(closes)) / closes[0] * 100
    metrics["volatility_pct"] = str(vol_pct) if vol_pct is not None else None
    metrics["candles"] = len(closes)

    # filtros hard
    fail(filters.f_spread(spread, mid, cfg.max_spread_pct))
    fail(filters.f_volume(volume, cfg.min_volume_24h))
    fail(filters.f_min_contract_affordable(
        spec.tick_size, spec.quanto_multiplier, mid or Decimal(0),
        spec.order_size_min, s.risk_max_margin_per_asset, Decimal(s.leverage)))
    fail(filters.f_volatility(vol_pct, cfg.vol_min_pct, cfg.vol_max_pct))
    if len(closes) < max(10, cfg.candle_count // 4):
        reasons.append("historico_insuficiente")
    if cfg.manual_exclude and symbol in cfg.manual_exclude:
        reasons.append("excluido_manualmente")

    components = {
        "grid": scoring.grid_score(closes),
        "liq": scoring.liquidity_score(volume, cfg.min_volume_24h, cfg.liq_ref_max),
        "vol": scoring.volatility_score(vol_pct, cfg.vol_min_pct, cfg.vol_max_pct),
        "funding": scoring.funding_score(funding),
        "trend": scoring.trend_score(closes),
        "spread": scoring.spread_score(spread_pct, cfg.max_spread_pct),
    }
    # spread entra dentro do peso de liquidez: média de liq+spread no peso 25
    components["liq"] = (components["liq"] + components.pop("spread")) / 2
    score = scoring.total_score(components)
    metrics["components"] = {k: str(v) for k, v in score.components.items()}

    eligible = not reasons and score.total >= cfg.min_score
    if not reasons and not eligible:
        reasons.append(f"score_abaixo_minimo:{score.total}")
    if cfg.manual_include and symbol in cfg.manual_include and not reasons:
        eligible = True
    return AssetEvaluation(symbol, score.total, eligible, reasons, metrics)


def run_scan(
    session: Session,
    specs: dict[str, ContractSpec],
    cache: MarketDataCache,
    candles_provider: Callable[[str, int, int], Sequence],
    cfg: ScannerConfig | None = None,
    symbols: list[str] | None = None,
) -> list[AssetEvaluation]:
    cfg = cfg or ScannerConfig()
    universe = symbols or sorted(specs.keys())
    results: list[AssetEvaluation] = []
    for sym in universe:
        tick_row = session.get(MarketTick, sym)
        candles = candles_provider(sym, cfg.candle_tf_s, cfg.candle_count)
        ev = evaluate_symbol(sym, specs.get(sym), cache, tick_row, candles, cfg)
        session.add(ScannerResult(
            symbol=sym, score=ev.score, eligible=ev.eligible,
            reasons=ev.reasons, metrics=ev.metrics,
            ts=datetime.now(timezone.utc),
        ))
        results.append(ev)
    session.flush()
    return results


def best_candidates(results: list[AssetEvaluation], limit: int = 3) -> list[str]:
    ok = [r for r in results if r.eligible]
    ok.sort(key=lambda r: r.score, reverse=True)
    return [r.symbol for r in ok[:limit]]
