# IMPLEMENTATION_PLAN — THANOS CRYPTO

Plano de execução derivado de `plano.md` §16. Cada fase lista entregáveis,
dependências e critérios de aceite verificáveis.

## Convenções do projeto

- Backend: `backend/` (Python 3.12, FastAPI, SQLAlchemy 2, SQLite WAL, Alembic,
  HTTPX, websockets, APScheduler-em-asyncio, pytest).
- Frontend: `frontend/` (React + TS + Vite + Tailwind + Recharts + TanStack Query).
- Simulação: `TRADING_MODE=PAPER`, `ENABLE_LIVE_TRADING=false` — nenhum endpoint
  privado de ordem é chamado nesta fase.
- Dinheiro/quantidades: `Decimal` (colunas `Numeric`), nunca float binário para
  contabilidade.
- Estratégia: modo **compatibilidade** fiel ao MQL4 + correções de segurança
  separadas e opt-in (ver `THANOS_ORIGINAL_ANALYSIS.md` §10).

## Fase 1 — Auditoria MQL4 ✅

- `docs/THANOS_ORIGINAL_ANALYSIS.md` com regras, defeitos (D1–D10) e política de
  conversão. Aceite: documento completo, referências de linha do original.

## Fase 2 — Estrutura do sistema

- `backend/requirements.txt`, `app/core/{config,logging}.py`,
  `app/database/{base,session}.py`, modelos SQLAlchemy (bots, contratos,
  mercado, scanner, sinais, ordens, posições/entradas, cestas, ledger, taxas,
  funding, equity, eventos, logs, auditoria), Alembic + migração inicial,
  `.env(.example)`, `frontend` scaffold Vite.
- Aceite: `alembic upgrade head` cria o banco; `uvicorn` sobe `/health`; WAL on.

## Fase 3 — Gate.io

- `exchange/gate_client.py` (REST: `GET /futures/usdt/contracts`,
  `/tickers`, `/candlesticks`, `/order_book`, `/funding_rate`),
  `exchange/contracts.py` (specs → `ContractSpec` com tick, quanto, min size),
  `exchange/market_data.py` (cache + staleness), `exchange/gate_websocket.py`
  (futures v4 ws, `futures.tickers`/`futures.order_book_update`, reconexão).
- Aceite: coleta real de specs/ticker BTC_USDT; marcação de dado velho bloqueia
  execuções (teste com relógio falso).

## Fase 4 — Simulador (paper broker)

- `execution/paper_broker.py` (market + pendentes STOP virtuais, Bid/Ask,
  parcial/basket close, cancelamento), `execution/portfolio.py` (carteira,
  margem isolada, equity, exposição, liquidação simulada),
  `execution/accounting.py` (ledger, taxas, funding, realized/unrealized),
  `execution/risk_manager.py` (limites $60 margem comprometida, $20/ativo,
  3 ativos, perda diária $3, dd $15 — todos parametrizáveis).
- Aceite: testes de contabilidade com `Decimal`; nenhuma ordem sem ledger;
  rejeição registrada com motivo.

## Fase 5 — Thanos

- `strategies/thanos/{config,signals,grid,sizing,trailing,basket,strategy}.py`
  reproduzindo §4–§7 da análise: pendentes perseguindo preço, progressão de
  lote, alvos por direção/auto-calculados, fechamento combinado em drawdown,
  trailing compat (off por padrão) e trailing corrigido por entrada.
- Aceite: testes de caracterização cobrindo os 25 cenários do plano §13
  relevantes à estratégia; diff comportamental documentado.

## Fase 6 — Scanner

- `scanner/{filters,scoring,scanner}.py`: elegibilidade (negociável, liquidez,
  spread, volume, volatilidade, funding, tendência, min-contract vs orçamento,
  dados frescos), score 0–100 com pesos 30/25/20/15/10, persistência de
  resultados e motivos.
- Aceite: tabela `scanner_results` populada; ativos inelegíveis rejeitados com
  motivo; nunca fecha posição por queda de score.

## Fase 7 — Dashboard

- 6 telas: Geral, Scanner, Operações, Desempenho por ativo, Configurações,
  Logs — dark mode, pt-BR, dados reais via API + SSE/WebSocket.
- Aceite: frontend consome API do backend sem dados mock em produção.

## Fase 8 — Testes + Backtest

- `backend/tests/` com os 25 cenários + fixtures determinísticas;
  `analytics/` + motor de backtest reusando estratégia e contabilidade
  (intrabar documentado, sem lookahead).
- Aceite: `pytest` verde; relatório de backtest com custos e limitações.

## Fase 9 — Linux

- `scripts/*.sh`, unidades `systemd/`, `docs/DEPLOY_LINUX.md`, backup SQLite.
- Aceite: serviço sobe após reboot, recupera estado, sem instância duplicada
  (lock file + `ProtectSystem`).

## Dependências entre fases

```
1 → 2 → 3 → 4 → 5 → 6 ─┐
              ↘        ├→ 7 → 8 → 9
                5 → 8 ─┘
```

## Rastreabilidade de correções

| Defeito | Tratamento | Modo |
|---|---|---|
| D1/D2/D10 trailing | `trailing.py` por entrada | `corrected` (opt-in) / `compat` reproduz assimetria |
| D3 margem | `RiskManager.check_order` obrigatório | sempre ativo |
| D4/D5 precedência/init | parênteses explícitos + init explícito + testes de caracterização | compat documentado |
| D6 RSI shift 0 | `rsi_shift` parametrizável (default 0 = compat) | ambos |
