# DATABASE — SQLite WAL

## Engine

- `sqlite:///./thanos_crypto.db` (env `DATABASE_URL`), WAL, `synchronous=NORMAL`,
  `foreign_keys=ON`, `busy_timeout=30s`.
- Migrações: Alembic (`backend/alembic`), `alembic upgrade head`.
- Valores monetários/quantidades: `DecimalType` (TEXT) — nunca float binário
  para contabilidade. `SUM/AVG` funcionam por coerção numérica do SQLite;
  `MAX/ORDER BY` em colunas monetárias deve ser feito em Python.

## Tabelas

| Tabela | Conteúdo |
|---|---|
| `bots` | instâncias de estratégia |
| `strategy_configs` | parâmetros **versionados** (imutável; nova versão a cada PUT) |
| `contracts` | specs Gate.io por símbolo |
| `market_ticks` | último book ticker por símbolo |
| `candles` | OHLCV persistido p/ backtest/indicadores |
| `scanner_results` | avaliações com score, elegibilidade, motivos, métricas |
| `signals` | sinais/ações geradas pela estratégia |
| `orders` | ordens virtuais (pendentes STOP, fills, rejeições, idempotency_key) |
| `baskets` | cestas por direção/símbolo |
| `entries` | entradas individuais (unidade do trailing corrigido) |
| `entry_stop_history` | histórico de SL/TP por entrada |
| `ledger` | TODAS as movimentações (deposit, realized_pnl, fee, funding, reset) |
| `funding_events` | aplicações de funding |
| `equity_history` | série temporal balance/equity/margem/exposição/dd |
| `asset_stats` | estatísticas incrementais por ativo |
| `risk_events` | rejeições e incidentes de risco |
| `exec_logs` | logs de execução |
| `audit_log` | auditoria de alterações de config |
| `bot_state` | chave-valor operacional (ex.: último funding por símbolo) |

## Backup

`scripts/backup_database.sh` → `sqlite3 .backup` (seguro com WAL), retenção 30.
