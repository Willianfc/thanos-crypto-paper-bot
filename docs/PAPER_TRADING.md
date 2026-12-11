# PAPER_TRADING

## Modelo de execução

| Evento | Regra |
|---|---|
| BUYSTOP (long) | dispara quando `ask ≥ trigger`; fill em `ask + slippage` |
| SELLSTOP (short) | dispara quando `bid ≤ trigger`; fill em `bid − slippage` |
| SL long / TP long | `bid ≤ SL` / `bid ≥ TP` — executa no preço do nível |
| SL short / TP short | `ask ≥ SL` / `ask ≤ TP` |
| Fechamento de cesta | marca no lado de saída do spread (long→bid, short→ask) |
| Slippage | `SLIPPAGE_TICKS × tick_size` (default 1) |
| Fill parcial | suportado no modelo (qty<restante); não usado na fase 1 |

## Custos

- Taxa taker `TAKER_FEE_RATE` (default 0.05%) sobre o nocional de abertura e
  de fechamento — ledger `fee`.
- Taxa maker `MAKER_FEE_RATE` reservada para futuros limit-fills.
- Funding: a cada `funding_interval` do contrato, `−rate × notional × sinal`
  (long paga funding positivo) — ledger `funding` + `funding_events`.

## Margem

- Isolada por entrada: `notional/leverage` alocada no fill, liberada no close.
- Liquidação simulada: quando `pnl_flutuante ≤ −(margem_alocada −
  notional×maint_rate)` a entrada é liquidada a mercado.
- Equity = balance + PnL flutuante (marcação conservadora no spread).

## Integridade

- Toda abertura/fechamento gera ledger — nunca posição sem registro.
- `idempotency_key` único evita ordem duplicada por repetição de evento.
- Execução exige `is_fresh` — dados velhos bloqueiam tudo.
- Estado completo no SQLite: reinício recupera pendentes e posições.
- Backtest usa o mesmo broker/contabilidade (sem lookahead; intrabar
  documentado em BACKTEST.md).

## Limitações da simulação

- Sem fila de ordem/liquidez de book: fills assumem profundidade infinita no
  melhor nível + slippage fixo.
- Funding usa o último rate conhecido no timestamp do evento — sem lookahead.
- Resultados são do simulador, nunca de conta real.
