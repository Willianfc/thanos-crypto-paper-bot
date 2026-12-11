# Thanos Crypto — Gate.io Futures Paper-Trading Bot

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-williandev-ff5e5b?logo=ko-fi&logoColor=white)](https://ko-fi.com/williandev)

A complete **paper-trading engine** that faithfully ports the *Thanos* MQL4 Expert Advisor to Gate.io USDT-settled futures. Real market data, 100% virtual balance — **no real orders, no API keys required**.

## Features

- **Faithful strategy port** — virtual BUYSTOP/SELLSTOP pending orders chasing price, `multiplier^n` grid progression, basket/direction/loss closings, RSI + trading-hours signals, full compatibility mode.
- **Corrected trailing stop** — three modes: `off` (default), `compat` (reproduces original defects) and `corrected` (individual per entry, symmetric, with history).
- **Realistic virtual broker** — fills on real Bid/Ask + slippage, maker/taker fees, funding, individual SL/TP, simplified liquidation, idempotent order creation.
- **Asset scanner** — 9 eligibility filters + 0–100 suitability score (30/25/20/15/10 weights) over all Gate.io USDT futures.
- **Risk management** — committed margin, per-asset margin, max simultaneous assets, daily loss limit, drawdown cap — rejections logged with reason.
- **6-screen React dashboard** — overview KPIs, scanner, operations, per-asset performance, versioned settings, live logs (SSE). Dark terminal theme, pt-BR UI.
- **Backtest module** — same engine and accounting as live simulation, documented intrabar limits.
- **39 passing pytest tests** covering all 25 spec scenarios.

## Stack

- **Backend** — Python 3.12, FastAPI, SQLAlchemy 2, SQLite (WAL), Alembic, HTTPX, websockets, pydantic-settings
- **Frontend** — React, TypeScript, Vite, Tailwind CSS, Recharts, TanStack Query
- **Infra** — Linux Ubuntu/Debian, systemd units, shell scripts. **No Docker.**

## Run

Requires Python ≥3.12 and Node.js ≥20 on Linux:

```bash
cp .env.example .env            # defaults are safe (PAPER mode)
./scripts/install.sh
./scripts/start_backend.sh      # API + engine, single instance via flock
./scripts/start_frontend.sh     # dashboard
```

Or manually — backend: `cd backend && uvicorn app.main:app --port 8000` · frontend: `cd frontend && npm run dev`. Tests: `./scripts/run_tests.sh` (or `cd backend && pytest`).

## Configuration

All variables are in `.env.example` — copy to `.env`. None are secrets; the system only calls **public** Gate.io endpoints:

- **`TRADING_MODE` / `ENABLE_LIVE_TRADING`** — keep `PAPER` / `false` (live trading is not implemented).
- **`INITIAL_VIRTUAL_BALANCE` / `LEVERAGE`** — virtual wallet (defaults: 100 USDT, 2x).
- **`RISK_*`** — margin committed/reserve, per-asset cap, simultaneous assets, daily loss and drawdown limits.
- **`MAKER_FEE_RATE` / `TAKER_FEE_RATE` / `SLIPPAGE_TICKS`** — simulated costs.
- **`GATE_*`** — public REST/WS endpoints and settle currency.
- **`DATABASE_URL`**, **`ENGINE_TICK_MS`**, **`SCANNER_INTERVAL_SECONDS`**, **`API_HOST`/`API_PORT`**, **`CORS_ORIGINS`**.

## Project structure

```
├── backend/app/          # FastAPI: api/, exchange/, execution/, scanner/,
│                         #   strategies/thanos/, analytics/, services/, models/
├── backend/alembic/      # DB migrations (20 tables)
├── backend/tests/        # pytest suite
├── frontend/             # React+TS dashboard
├── docs/                 # architecture, strategy analysis, risk, deploy, tests…
├── scripts/              # install/start/test/backup shell scripts
├── systemd/              # service units
└── THANOS~.mq4           # original EA source under study
```

## Known limitations

- Paper trading only — `ENABLE_LIVE_TRADING` stays `false`; private order endpoints are not implemented.
- Simplified liquidation model; OHLCV backtests can't resolve intra-candle event order (documented).
- systemd deploy scripts delivered but not yet validated on a production Linux box.
- `npm audit` reports 9 frontend vulnerabilities; Recharts 2.x deprecation notice (v3 migration pending).
- Waka Waka strategy: architecture prepared (`strategies/`), not yet implemented.

## ☕ Support this project

This project is open-source and free. If it helped you, consider supporting —
it helps keep development going and new bots coming.

[![Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/williandev)

**Crypto donations**

| Coin | Address |
|-------|----------|
| Solana (SOL) | `G72iZdL88jHPgU3N2nPACVea9vrXJnMPBEwFp7MKg1S3` |
| Ethereum (ETH) | `0x9B61b863a3B88feCb98F7530e6Caf7D620a35E6f` |
| Bitcoin (BTC) | `bc1qc7ds7jtypuc9tu09x8txvx5pfxaap8qtae7at7` |

**Contact:** willianfcamara.dev@gmail.com

---

# Thanos Crypto — Bot de Paper-Trading para Futuros da Gate.io

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-williandev-ff5e5b?logo=ko-fi&logoColor=white)](https://ko-fi.com/williandev)

Motor completo de **paper-trading** que porta fielmente o Expert Advisor MQL4 *Thanos* para futuros liquidados em USDT da Gate.io. Dados reais de mercado, saldo 100% virtual — **sem ordens reais, sem chaves de API**.

## Features

- **Port fiel da estratégia** — ordens pendentes virtuais BUYSTOP/SELLSTOP perseguindo o preço, progressão de grade `multiplicador^n`, fechamentos por cesta/direção/perda, sinais RSI + horário, modo de compatibilidade completo.
- **Trailing stop corrigido** — três modos: `off` (padrão), `compat` (reproduz os defeitos originais) e `corrected` (individual por entrada, simétrico, com histórico).
- **Broker virtual realista** — fills em Bid/Ask reais + slippage, taxas maker/taker, funding, SL/TP individuais, liquidação simplificada, criação de ordens idempotente.
- **Scanner de ativos** — 9 filtros de elegibilidade + score 0–100 (pesos 30/25/20/15/10) sobre todos os futuros USDT da Gate.io.
- **Gestão de risco** — margem comprometida, margem por ativo, máximo de ativos simultâneos, perda diária e drawdown — rejeições registradas com motivo.
- **Dashboard React com 6 telas** — KPIs gerais, scanner, operações, desempenho por ativo, configurações versionadas, logs ao vivo (SSE). Tema dark de terminal, UI em pt-BR.
- **Módulo de backtest** — mesmo motor e mesma contabilidade da simulação ao vivo, limites intrabar documentados.
- **39 testes pytest verdes** cobrindo os 25 cenários do spec.

## Stack

- **Backend** — Python 3.12, FastAPI, SQLAlchemy 2, SQLite (WAL), Alembic, HTTPX, websockets, pydantic-settings
- **Frontend** — React, TypeScript, Vite, Tailwind CSS, Recharts, TanStack Query
- **Infra** — Linux Ubuntu/Debian, unidades systemd, scripts shell. **Sem Docker.**

## Como rodar

Requer Python ≥3.12 e Node.js ≥20 no Linux:

```bash
cp .env.example .env            # padrões são seguros (modo PAPER)
./scripts/install.sh
./scripts/start_backend.sh      # API + motor, instância única via flock
./scripts/start_frontend.sh     # dashboard
```

Ou manualmente — backend: `cd backend && uvicorn app.main:app --port 8000` · frontend: `cd frontend && npm run dev`. Testes: `./scripts/run_tests.sh` (ou `cd backend && pytest`).

## Configuração

Todas as variáveis estão em `.env.example` — copie para `.env`. Nenhuma é secreta; o sistema só chama endpoints **públicos** da Gate.io:

- **`TRADING_MODE` / `ENABLE_LIVE_TRADING`** — mantenha `PAPER` / `false` (trading real não está implementado).
- **`INITIAL_VIRTUAL_BALANCE` / `LEVERAGE`** — carteira virtual (padrão: 100 USDT, 2x).
- **`RISK_*`** — margem comprometida/reserva, teto por ativo, ativos simultâneos, limites de perda diária e drawdown.
- **`MAKER_FEE_RATE` / `TAKER_FEE_RATE` / `SLIPPAGE_TICKS`** — custos simulados.
- **`GATE_*`** — endpoints públicos REST/WS e moeda de liquidação.
- **`DATABASE_URL`**, **`ENGINE_TICK_MS`**, **`SCANNER_INTERVAL_SECONDS`**, **`API_HOST`/`API_PORT`**, **`CORS_ORIGINS`**.

## Estrutura do projeto

```
├── backend/app/          # FastAPI: api/, exchange/, execution/, scanner/,
│                         #   strategies/thanos/, analytics/, services/, models/
├── backend/alembic/      # Migrações do banco (20 tabelas)
├── backend/tests/        # Suíte pytest
├── frontend/             # Dashboard React+TS
├── docs/                 # arquitetura, análise da estratégia, risco, deploy, testes…
├── scripts/              # scripts shell de install/start/test/backup
├── systemd/              # unidades de serviço
└── THANOS~.mq4           # código-fonte original do EA em estudo
```

## Limitações conhecidas

- Somente paper-trading — `ENABLE_LIVE_TRADING` permanece `false`; endpoints privados de ordens não são implementados.
- Modelo de liquidação simplificado; backtests em OHLCV não resolvem a ordem dos eventos dentro do candle (documentado).
- Scripts de deploy systemd entregues, mas ainda não validados em produção.
- `npm audit` reporta 9 vulnerabilidades no frontend; aviso de deprecação do Recharts 2.x (migração para v3 pendente).
- Estratégia Waka Waka: arquitetura preparada (`strategies/`), ainda não implementada.

## ☕ Apoie o projeto

Este projeto é open-source e gratuito. Se ele te ajudou, considere apoiar —
ajuda a manter o desenvolvimento e novos bots chegando.

[![Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/williandev)

**Doações em cripto**

| Moeda | Endereço |
|-------|----------|
| Solana (SOL) | `G72iZdL88jHPgU3N2nPACVea9vrXJnMPBEwFp7MKg1S3` |
| Ethereum (ETH) | `0x9B61b863a3B88feCb98F7530e6Caf7D620a35E6f` |
| Bitcoin (BTC) | `bc1qc7ds7jtypuc9tu09x8txvx5pfxaap8qtae7at7` |

**Contato:** willianfcamara.dev@gmail.com
