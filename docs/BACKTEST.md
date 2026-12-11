# BACKTEST

`app/analytics/backtest.py` — replay de candles pelo **mesmo**
`PaperBroker`/`ThanosStrategy`/contabilidade do live, em sessão sqlite
isolada em memória.

## Modelo de execução intrabar

Cada candle gera 4 ticks sintéticos: `O → extremo contrário → extremo do
fechamento → C` (candle de alta: O→L→H→C; de baixa: O→H→L→C). Bid/Ask são
sintetizados como `preço ± spread/2`.

**LIMITAÇÃO FUNDAMENTAL**: OHLCV não revela a ordem real dos eventos dentro
do candle. Dois caminhos possíveis entre os extremos produzem execuções
diferentes (ex.: SL vs. fill de pendente primeiro). A heurística acima é uma
aproximação documentada — resultados são estimativas, não resultado real.

## Sem lookahead

- Triggers/fills só usam o preço do tick corrente.
- Indicadores só veem `history[-count:]` até o candle corrente.
- Funding usa o último rate conhecido (não futuro).

## Uso

```python
from app.analytics.backtest import BacktestRunner, fetch_candles
from app.strategies.thanos.config import ThanosParams
from app.exchange.contracts import ContractSpec

candles = fetch_candles("BTC_USDT", "15m", 500)
report = BacktestRunner(spec, ThanosParams(...)).run(candles)
```

Retorna `BacktestReport`: curva de equity por candle, trades, wins, pnl,
fees, max drawdown, posições abertas no fim.

## Boas práticas (spec §12)

- Separar calibração (60–70% inicial) de validação (restante).
- Custos incluídos sempre; slippage configurável.
- Evitar otimização exaustiva — preferir robustez entre períodos.
