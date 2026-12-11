# GATE_API_INTEGRATION

Base: `https://api.gateio.ws/api/v4` — Futures USDT-M (`settle=usdt`).
Apenas endpoints **públicos**; modo PAPER não usa endpoints privados.

## REST usado

| Endpoint | Uso |
|---|---|
| `GET /futures/usdt/contracts` | universo + specs (tick, quanto, min/max size, maint. rate, funding_interval, in_delisting, enable_trading) |
| `GET /futures/usdt/tickers` | seed de bid/ask/last, volume 24h, funding, mark price |
| `GET /futures/usdt/candlesticks` | candles p/ RSI, trailing, scanner, backtest |
| `GET /futures/usdt/order_book` | profundidade (scanner/métricas) |
| `GET /futures/usdt/funding_rate` | histórico de funding |

## WebSocket `wss://fx-ws.gateio.ws/v4/ws/usdt`

| Canal | Payload usado | Papel |
|---|---|---|
| `futures.book_ticker` | `s,b,a` | **fonte de execução** — bid/ask reais p/ triggers e fills |
| `futures.tickers` | `contract,last,mark,funding,volume` | telemetria e scanner |
| `futures.ping` | — | keepalive a cada 25s |

## Reconexão (spec §8)

`GateWsClient` reconecta com backoff 1→30s. Na queda: marca `disconnected`,
o cache para de receber updates → `is_fresh` falha → **execuções bloqueadas**
automaticamente pelo staleness. Ao voltar: re-subscribe e retomada após dado
fresco. Não há gap silencioso porque o motor só executa com `is_fresh`.

## Campos de contrato mapeados

`name`→symbol, `order_price_round`→tick_size, `quanto_multiplier`→quanto,
`order_size_min/max`, `leverage_max`, `maintenance_rate`, `funding_interval`,
`in_delisting`, `enable_trading`, `underlying`.

## Observações

- TradFi (XAU/XAG) e pares Forex Gate são produtos separados; só entram se
  expostos pela mesma API de futuros — o scanner já filtra pelo que a API
  devolve, sem supor paridade de interfaces.
- Sem chave de API nesta fase: dados públicos não exigem autenticação.
