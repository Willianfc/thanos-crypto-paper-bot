# KNOWN_LIMITATIONS

## Simulador

- **Profundidade infinita**: fills assumem o melhor bid/ask + slippage fixo;
  sem fila de ordem nem impacto de mercado.
- **Funding**: usa o último rate conhecido no evento agendado; histórico real
  não é backfilled em live (é em backtest futuro).
- **Liquidação**: modelo simplificado (margem isolada − manutenção), não
  replica a lógica completa de tiers da Gate.io.
- **Parciais**: modelo suporta, mas a estratégia não emite fechamentos
  parciais nesta fase.

## Estratégia

- **Descompilado**: precedência `&&`/`||` e zero-init são inferidos; testes de
  caracterização fixam o comportamento, mas divergências residuais são
  possíveis (ver D4/D5 da análise).
- **RSI shift 0**: barra corrente repinta (fidelidade ao original).
- **`point_value`**: default = tick_size. Distâncias em "pontos" MQL4 são uma
  adaptação — calibrar por ativo é responsabilidade do operador.
- **`base_contracts`**: tradução lote→contrato é arbitrária e configurável.

## Integração

- **WS only book_ticker**: execução usa melhor bid/ask, não o book completo.
- **Scanner**: volatilidade por candles de 15m×96 (~24h) — sensível à janela.
- **SSE**: stream de estado leve (1s); dados pesados via polling TanStack.

## Infra

- SQLite WAL: concorrência adequada ao escopo; Postgres só em fase futura.
- `vite preview` para servir o frontend é suficiente nesta fase (não é CDN).
- Sem autenticação no dashboard — rodar em rede confiável.
