# STRATEGY_PORTING — MQL4 → Python

Mapa de equivalências entre `THANOS~.mq4` e `backend/app/strategies/thanos/`.
Ver `THANOS_ORIGINAL_ANALYSIS.md` para a análise linha a linha.

## Mapa

| MQL4 | Python | Arquivo |
|---|---|---|
| `start()` completo | `ThanosStrategy.on_tick` | strategy.py |
| agregação Li_80/Ld_16/price_1xx | `direction_state` | basket.py |
| novas pendentes (505–544) | `new_*_trigger`, `should_place_*` | grid.py |
| mover pendentes (559–578) | `moved_*_target`, `should_move_*` | grid.py |
| lotes `Order×Mult^n + n×Inc` | `grid_lots`, `contracts_for_level` | sizing.py |
| `f0_3` trailing | `sl_candidate`, `candle/fractal/points_*` | trailing.py |
| condições 441/447 | `compat_apply_long/short` | trailing.py |
| `f0_2` fechamento | `broker.close_direction/close_all` | paper_broker.py |
| `f0_6` horário | `signals.trading_hours_ok` | signals.py |
| `iRSI(shift 0)` | `signals.rsi` (último close disponível) | signals.py |
| `f0_0` normalização TF | `trailing._tf_seconds` | trailing.py |
| SL/TP por posição (393–412) | `_apply_static_sl_tp` | strategy.py |
| `MODE_STOPLEVEL` | `stop_level_points` param | config.py |
| `MODE_TICKVALUE` | `quanto_multiplier × point_value` | contracts.py |
| `AccountFreeMargin` | `portfolio_state.free_margin` | portfolio.py |
| pendentes OP_BUY/SELLSTOP | `orders(kind=stop_entry)` | paper_broker.py |

## Modos de execução da estratégia

| Modo | O que muda | Uso |
|---|---|---|
| compatibilidade (default) | todas as regras originais, trailing off | baseline p/ comparação |
| `trailing_mode=compat` | trailing por direção c/ média da cesta (reproduz D1/D2) | estudo do defeito |
| `trailing_mode=corrected` | trailing individual por entrada, simétrico | operação recomendada |

## Correções vs. compatibilidade

- **D3 (margem)**: o original ignora a checagem quando `EA_makes_first_order`
  — no port, `RiskManager.check_order` roda SEMPRE no fill. A decisão de
  *armar* a pendente reproduz o original; a de *executar* é sempre segura.
- **D4/D5**: parênteses explícitos e inicialização explícita; testes de
  caracterização em `tests/` fixam o comportamento inferido.
- **D6**: `Timeframe_indicator`/`rsi_shift` parametrizável (default compat).

## Conversão de unidades

- "ponto" = `point_value` (default `tick_size` do contrato; override por
  símbolo via `ConversionPolicy.point_overrides` ou `point_value` no config).
- "lote" = `base_contracts` contratos por unidade de `Order_lotsize`.
- Lucro por direção em USDT (equivale à moeda da conta MT4).
