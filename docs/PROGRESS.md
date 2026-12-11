# PROGRESS — THANOS CRYPTO

Atualizado em: 2026-11-11

## Fase 1 — Auditoria MQL4 ✅

- `docs/THANOS_ORIGINAL_ANALYSIS.md`: estratégia completa, regras de
  entrada/saída, defeitos D1–D10, política de conversão Gate.io.
- `docs/IMPLEMENTATION_PLAN.md`: fases, dependências, critérios.

## Fase 2 — Estrutura ✅

- Backend FastAPI + SQLAlchemy 2 + SQLite WAL + Alembic (migração inicial
  gerada e aplicada).
- `DecimalType` TEXT — contabilidade sem float binário.
- `.env`/`.env.example`, config pydantic-settings, logs JSON.
- Scaffold React+Vite+TS.

## Fase 3 — Gate.io ✅

- `gate_client.py` REST (contracts, tickers, candlesticks, order_book,
  funding_rate) com mapeamento `ContractSpec`.
- `gate_websocket.py` — `futures.book_ticker` + `futures.tickers`,
  ping, reconexão com backoff, subscribe thread-safe, ack de erro logado.
- `market_data.py` — cache com staleness bloqueante.

## Fase 4 — Simulador ✅

- `paper_broker.py`: pendentes STOP virtuais, fills em Bid/Ask + slippage,
  SL/TP individuais, fechamento por entrada/cesta/direção/tudo, liquidação
  simplificada, idempotência.
- `accounting.py`: ledger único de verdade + realized_today.
- `portfolio.py`: balance/equity/margem/exposição.
- `risk_manager.py`: todos os limites do spec §6, rejeição com motivo.

## Fase 5 — Thanos ✅

- Port fiel: sinais RSI/horário, pendentes perseguindo preço, progressão
  `mult^n`, fechamentos por direção/combinado/perda, bloqueios por
  Maximum_allowed_loss.
- Trailing: `off` (default), `compat` (reproduz D1/D2), `corrected`
  (individual por entrada, simétrico, com histórico).

## Fase 6 — Scanner ✅

- `filters.py` (9 filtros com motivo), `scoring.py` (0–100, pesos
  30/25/20/15/10), `scanner.py` (persistência + candidatos).

## Fase 7 — Dashboard ✅

- 6 telas: Geral (KPIs + equity/balance), Scanner, Operações, Desempenho,
  Configurações (versionada), Logs. Dark terminal, pt-BR, TanStack Query.
- `npm run build` verde.

## Fase 8 — Testes + Backtest ✅

- **39 testes pytest verdes** cobrindo os 25 cenários do spec §13.
- `analytics/backtest.py` — mesmo motor, intrabar documentado.

## Fase 9 — Linux ✅ (entregue, validação em produção pendente)

- `scripts/{install,start_backend,start_frontend,run_tests,backup_database}.sh`
- `systemd/thanos-{backend,frontend}.service` (Restart, journald, hardening,
  flock instância única).
- `docs/DEPLOY_LINUX.md`.

## Live smoke test (2026-11-11) ✅

- Engine contra Gate.io real: bootstrap 1081 contratos, scanner top-40 por
  volume → ZEC/SPCX/CRV, WS `futures.book_ticker` com bid/ask ao vivo,
  6 ordens pendentes virtuais BUYSTOP/SELLSTOP criadas, 80 linhas de
  scanner persistidas. Zero ordens reais (somente endpoints públicos GET).
- API: 8 endpoints 200 (`/health`, `/api/overview`, `/api/scanner`,
  `/api/operations`, `/api/equity/history`, `/api/performance`,
  `/api/config`, `/api/logs`).
- Alembic `upgrade head` em DB limpa → 20 tabelas.
- Bugs corrigidos no smoke: canal WS errado (`book_tickers`→`book_ticker`),
  `subscribe()` chamado de thread do executor (`no running event loop`),
  migração sem `import app`, ACKs de erro do WS engolidos.

## Pendências conhecidas

- Deploy Linux/systemd não testado (sem WSL nesta máquina).
- npm audit: 9 vulnerabilidades (8 moderadas, 1 alta) no frontend.
- Recharts 2.x tem aviso de deprecação (v3 existe; migração futura).
- Waka Waka: arquitetura preparada (`strategies/`), não implementado.
