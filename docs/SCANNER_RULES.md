# SCANNER_RULES

## Pipeline

`scanner.run_scan` → por símbolo: `evaluate_symbol`
(filtros hard → métricas → score) → `scanner_results` persistido
→ `best_candidates(top N)` alimenta o universo do motor.

Independente do motor: produz candidatos; a decisão de operar é sempre da
estratégia + RiskManager. **Nunca** fecha posição por queda de score.

## Filtros hard (rejeitam com motivo)

| Filtro | Motivo | Default |
|---|---|---|
| contrato desconhecido | `contrato_desconhecido` | — |
| em delisting / trading off | `em_deslistagem` / `trading_desabilitado` | — |
| quote ausente ou velha | `dados_desatualizados` | >3s |
| spread% > máx | `spread_alto:X%` | 0.1% |
| volume 24h < mín | `volume_baixo` | 500k USDT |
| margem do contrato mínimo > limite por ativo | `contrato_min_excede_margem` | $20 @2× |
| volatilidade fora da faixa | `volatilidade_baixa/excessiva` | 0.5–15% |
| candles insuficientes | `historico_insuficiente` | <24 |
| exclusão manual | `excluido_manualmente` | cfg |
| score < mínimo | `score_abaixo_minimo:X` | 40 |

## Score 0–100

| Componente | Peso | Fórmula |
|---|---:|---|
| grid-friendly | 30 | `Σ\|Δclose\| / (\|close_n−close_0\|+ε)`, clip /20 — oscilação sem deslocamento líquido pontua alto |
| liquidez+spread | 25 | média de `log10(vol) normalizado` e `1 − spread%/max%` |
| volatilidade | 20 | gaussiana `exp(−½z²)` centrada no meio da faixa ideal |
| funding/custos | 15 | `1 − \|funding\|/0.1%` |
| tendência | 10 | `1 − \|net\|/range` — mercado sem direção favorece grid |

Score é **adequação à estratégia**, não probabilidade de lucro.

## Ativos iniciais

O universo é todo o conjunto USDT-M da API; BTC/ETH/SOL são fallback quando o
scanner não retorna elegíveis. XAU/XAG/FX entram apenas se expostos pela
mesma API de futuros.
