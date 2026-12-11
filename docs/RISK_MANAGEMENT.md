# RISK_MANAGEMENT

## Limites (config experimentais, .env)

| Limite | Default | Ação ao atingir |
|---|---:|---|
| `INITIAL_VIRTUAL_BALANCE` | $100 | — |
| `LEVERAGE` | 2× | — |
| `RISK_MAX_COMMITTED_MARGIN` | $60 | **rejeita nova ordem** |
| `RISK_MARGIN_RESERVE` | $40 | rejeita se margem livre < reserva + nova |
| `RISK_MAX_MARGIN_PER_ASSET` | $20 | **rejeita nova ordem** |
| `RISK_MAX_SIMULTANEOUS_ASSETS` | 3 | **rejeita nova ordem** |
| `RISK_DAILY_LOSS_LIMIT` | $3/dia | **bloqueia novas entradas** até o próximo dia UTC |
| `RISK_DRAWDOWN_LIMIT` | $15 | **bloqueia novas entradas** (ação configurável) |

Semântica explícita (spec §6): limites de perda/drawdown **interrompem novas
entradas** — posições abertas continuam expostas e são geridas pelas regras da
estratégia/liquidação. `drawdown_action` pode ser trocado para `close_all` em
versão futura (documentar a mudança no changelog de config).

## Validação por ordem (RiskManager.check_order)

1. `size` dentro de `[order_size_min, order_size_max]` do contrato
2. margem necessária = `notional(leverage)` ≤ cada teto aplicável
3. margem por ativo + nova ≤ $20
4. margem comprometida total + nova ≤ $60
5. margem livre − nova ≥ reserva $40
6. sem bloqueio de perda diária / drawdown

Rejeição → `orders.status=rejected` + `reject_reason` + `risk_events`.

## Drawdown

`peak_equity` por bot em memória, **semente do máximo histórico de
`equity_history` no boot** — drawdown sobrevive a reinícios.

## Proteções herdadas do original

- `Maximum_allowed_loss` por direção bloqueia novas pendentes daquela direção
- `Loss_for_closing` fecha a cesta da direção em perda limite
- fechamento combinado em drawdown da cesta (`Close_loss_by_drawdown`)
- staleness de mercado bloqueia toda execução
- instância única: `flock` + systemd singleton

## Diferença-chave do original

O MQL4 tinha checagem de margem inócua (defeito D3). Aqui **nenhuma ordem
executa sem RiskManager** — mesmo quando a lógica compat decide armar a
pendente, o fill é reavaliado e rejeitado com motivo registrado.
