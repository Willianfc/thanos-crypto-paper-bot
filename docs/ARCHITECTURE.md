# ARCHITECTURE — THANOS CRYPTO

## Visão geral

```
Gate.io Futures (dados públicos)
        │  WS book_ticker / tickers         REST (bootstrap, candles)
        ▼                                    ▼
┌─────────────────────────────────────────────────────┐
│ TradingEngine (asyncio) — services/engine.py        │
│  MarketDataCache (bid/ask + staleness)              │
│  ├─ PaperBroker — pendentes STOP, fills, SL/TP, liq │
│  ├─ ThanosStrategy — port fiel do MQL4              │
│  ├─ RiskManager — margem/exposição/perda diária/dd  │
│  ├─ Scanner — elegibilidade + score 0–100           │
│  └─ Accounting — ledger único de verdade            │
└──────────────┬──────────────────────────────────────┘
               │ SQLAlchemy 2 (sync)
        SQLite WAL — todo o estado
               │
   FastAPI /api/* ── SSE ──► React dashboard (Vite+TS)
```

## Fluxo de um tick

1. `GateWsClient` recebe `futures.book_ticker` → atualiza `MarketDataCache`
   e marca o símbolo como dirty.
2. `_tick_loop` (engine_tick_ms=250ms): por símbolo dirty com dado fresco:
   - `broker.on_tick`: liquidações → SL/TP individuais → triggers de pendentes
   - `strategy.on_tick`: estado das cestas → fechamentos → novas/mover pendentes
   - commit atômico por ciclo.
3. Tarefas periódicas: equity (30s), candles (60s), scanner (300s),
   persistência de ticks (60s), funding (300s, por intervalo do contrato).

## Decisões-chave

- **Estado no banco, não em memória**: entradas, pendentes e ledger são
  consultados a cada tick — reinício não recria nada (spec §8).
- **Ordens virtuais**: `orders.status=pending` com `trigger_price`; fill
  ocorre quando ask (long) ou bid (short) cruza o trigger — Bid/Ask reais.
- **DecimalType (TEXT)**: contabilidade sem float binário (spec §10).
- **Idempotência**: `orders.idempotency_key` único — repetição de evento não
  duplica ordem.
- **Estratégia plugável**: `strategies/<nome>/` isolada; `base_strategy`
  planejada para o Waka Waka (fase futura).

## Módulos

| Módulo | Papel |
|---|---|
| `exchange/` | REST/WS Gate.io, specs de contrato, cache de mercado |
| `execution/` | broker virtual, carteira, risco, contabilidade |
| `strategies/thanos/` | config, sinais (RSI/horas), grid, sizing, trailing, cesta |
| `scanner/` | filtros de elegibilidade, score, runner |
| `analytics/` | métricas e backtest |
| `services/engine.py` | orquestração asyncio |
| `api/` | REST + SSE para o dashboard |
