# Análise do THANOS~.mq4 (cm_EA_TSO)

Documento de auditoria obrigatório — Fase 1 do `plano.md`.

O arquivo analisado é uma **descompilação** (ex4-to-mq4 4.0.509.5) de um EA de
autoria `cmillion@narod.ru` (linhas 1–7). Nomes de variáveis e funções são
gerados (`Ld_*`, `Li_*`, `price_*`, `f0_*`), e o código contém artefatos típicos
de descompilador que precisam ser tratados com cuidado. Todas as referências de
linha abaixo dizem respeito a `THANOS~.mq4`.

---

## 1. Visão geral da estratégia

O Thanos é um EA de **grade (grid) bidirecional com ordens pendentes STOP** que
opera simultaneamente nos dois sentidos (BUY e SELL) sobre um único símbolo.

A mecânica central:

1. Mantém **no máximo uma ordem pendente por direção**: um `OP_BUYSTOP` acima
   do Ask e um `OP_SELLSTOP` abaixo do Bid.
2. A primeira pendente fica a `First_step` pontos do preço; quando há posições
   abertas na direção, a pendente fica a `Minimum_price_distance` do preço, mas
   é **reposicionada continuamente** (a cada tick) para perseguir o preço —
   desde que respeite `Distance_between_orders` em relação às extremas da grade.
3. Quando a pendente é acionada, uma nova posição se junta à "cesta" daquela
   direção; a próxima pendente recalcula preço e **lote progressivo**
   (martingale multiplicativo + incremento aditivo).
4. Saídas: alvo de lucro por direção (fixo ou auto-calculado), fechamento
   combinado das duas direções quando uma está em drawdown, stop de perda por
   direção, stop-loss/take-profit individual opcionais e trailing stop por
   candles/fractais/pontos.

É uma estratégia de **reversão à média com recuperação**: as pendentes STOP são
posicionadas de modo que novas entradas ocorram quando o preço **retorna** em
direção à cesta (a buystop abaixo da compra mais baixa dispara na recuperação; a
sellstop acima da venda mais alta dispara no recuo).

---

## 2. Parâmetros (externs) — linhas 9–60

| Parâmetro | Default | Papel |
|---|---|---|
| `Allow_BUY` / `Allow_SELL` | true | Habilita direção |
| `EA_makes_first_order` | true | EA abre a primeira pendente sem ordem manual prévia |
| `Open_order_on_trend` | false | Permite entradas além da extrema da grade (modo momentum) |
| `First_step` | 10 | Distância (pontos) da 1ª pendente ao preço |
| `Minimum_price_distance` | 30 | Distância mínima da pendente ao preço quando a grade existe |
| `Move_step` | 5 | Histerese mínima para reposicionar a pendente |
| `Distance_between_orders` | 30 | Distância mínima entre posições da grade |
| `Maximum_allowed_loss` | 100000 | Perda (moeda da conta) por direção que bloqueia novas pendentes |
| `Close_loss_by_drawdown` | 10 | Limiar de drawdown por direção que comuta o modo de fechamento |
| `Order_lotsize` | 0.1 | Lote base |
| `Increase_lotsize_by` | 0.0 | Incremento aditivo por nível |
| `Multiply_lotsize_by` | 1.5 | Multiplicador martingale |
| `Round_lotsize_to_decimals` | 2 | Casas decimais do lote |
| `Profit_for_closing_2_directions` | 10 | Lucro combinado p/ fechar tudo em modo drawdown |
| `Profit_for_closing_1_direction` | 50 | Lucro por direção p/ fechar a cesta |
| `Auto_calculated_profit` | 50 | Se ≠0: alvo = lotes × pontos × tickvalue |
| `Loss_for_closing` | 100000 | Perda por direção que força fechamento da cesta |
| `Trailing_type` | 1 | 0=off, 1=candles, 2=fractals, >2=pontos |
| `Trailing_step` | 0 | Passo mínimo de avanço do SL (pontos) |
| `Minimum_trailing_profit` | 10 | Lucro mínimo (pontos) sobre a média da cesta p/ ativar |
| `Padding_by_fractals_or_candles` | 0 | Folga aplicada ao extremo do candle/fractal |
| `Timeframe_fractals_or_candles` | 15 | TF do trailing (minutos; normalizado por `f0_0`) |
| `Stoploss` / `Takeprofit` | 0 | SL/TP individuais (pontos), aplicados a cada posição |
| `Opening_1_order_on_indicators` | false | Gate RSI para a 1ª entrada de cada direção |
| `Oversold_zone` / `Overbought_zone` | 15 / 85 | Zonas RSI |
| `RSI_Period` / `Timeframe_indicator` | 5 / 0 | Período e TF do RSI (0 = TF do gráfico) |
| `StartHour` / `EndHour` | 0 / 24 | Janela de negociação (`f0_6`) |
| `Magic` | 777 | Magic number; comentário de ordem `"cm_EA_TSO"` |

Ajustes em `init()` (linhas 64–75, 317–319):

- `G_slippage_336 = 30` em brokers de 3/5 dígitos.
- `Gi_324 = MODE_STOPLEVEL`; `Distance_between_orders` e `First_step` são
  elevados ao STOPLEVEL se menores.
- `Close_loss_by_drawdown`, `Maximum_allowed_loss` e `Loss_for_closing` são
  **negados** (passam a ser comparações contra lucro ≤ valor negativo).

---

## 3. Estrutura do `start()` — variáveis derivadas (linhas 330–430)

Loop sobre `OrdersTotal()` coleta, por símbolo+Magic:

| Variável | Significado |
|---|---|
| `Li_80` / `Li_84` | nº de posições OP_BUY / OP_SELL |
| `Li_88` / `Li_92` | nº de pendentes OP_BUYSTOP / OP_SELLSTOP |
| `Ld_24` / `Ld_32` | soma de lotes BUY / SELL |
| `Ld_164` / `Ld_156` | Σ(preço × lote) BUY / SELL → **preço médio ponderado** `price_172` (buy), `price_180` (sell) |
| `Ld_16` / `Ld_8` | lucro flutuante BUY / SELL (profit + swap + commission) |
| `price_108` | **maior** preço entre BUYs **e BUYSTOP** |
| `price_116` | **menor** preço entre BUYs |
| `price_132` | **menor** preço entre SELLs **e SELLSTOP** |
| `price_124` | **maior** preço entre SELLs |
| `price_140` / `ticket_100` | preço/ticket do BUYSTOP existente |
| `price_148` / `ticket_104` | preço/ticket do SELLSTOP existente |

Observação: `price_108`/`price_132` incluem a pendente da direção — usados no
modo `Open_order_on_trend`.

### SL/TP individuais (linhas 393–412)

Posição sem SL recebe `entry ∓ Stoploss×Point` quando `Stoploss ≥ STOPLEVEL`;
idem para TP. Aplicado posição a posição via `OrderModify`.

---

## 4. Condições de fechamento (linhas 455–503)

Ordem exata de avaliação (com `Close_loss_by_drawdown`, `Maximum_allowed_loss`,
`Loss_for_closing` já negados):

1. **Alvos por direção** — `Ld_196` (buy) / `Ld_204` (sell):
   - `Auto_calculated_profit == 0` → ambos = `Profit_for_closing_1_direction`.
   - Senão → `lotes_da_direção × Auto_calculated_profit × MODE_TICKVALUE`
     (lucro se a média da cesta andar `Auto_calculated_profit` pontos a favor).
2. `if (Ld_16 > DD && Ld_8 > DD)` — **nenhuma** direção abaixo do limiar de
   drawdown (−10 default):
   - `Ld_16 ≥ Ld_196` → `f0_2(1)` — fecha todas as BUYs (+pendente).
   - `Ld_8 ≥ Ld_204` → `f0_2(-1)` — fecha todas as SELLs (+pendente).
3. `else` — **ao menos uma** direção em drawdown > limiar:
   - `Ld_16 + Ld_8 ≥ Profit_for_closing_2_directions` → `f0_2(0)` — fecha
     **tudo** (as duas cestas + as duas pendentes).
4. `Ld_16 ≤ Loss_for_closing` → `f0_2(1)`; `Ld_8 ≤ Loss_for_closing` →
   `f0_2(-1)` (stop de perda da cesta por direção).
5. `Ld_16 ≤ Maximum_allowed_loss` → direção BUY marcada "Do not open" (bloqueia
   novas pendentes sem fechar as existentes); idem SELL.

`f0_2(dir)` (linhas 583–643): fecha posições e **deleta pendentes** da direção
(1=BUY, −1=SELL, 0=ambas), com retry até 10× tratando `INVALID_PRICE` (129) e
`TRADE_CONTEXT_BUSY` (146).

---

## 5. Abertura de novas pendentes (linhas 505–544)

### BUY (linhas 505–524) — só se `Li_88 == 0` (sem buystop), BUY não bloqueado, `Allow_BUY`

- **Sem posições** (`Li_80 == 0`): `price_212 = Ask + First_step×Point`,
  **se** `RSI < Oversold_zone` **ou** indicadores desabilitados; senão 0.
- **Com posições**: `price_212 = Ask + Minimum_price_distance×Point`;
  se `price_212 < price_116 − Distance_between_orders×Point` →
  `price_212 = Ask + Distance_between_orders×Point` (garante que a pendente
  nunca fique abaixo do fundo da grade menos um passo).
- **Condição de emissão**: `Li_80 == 0` **ou**
  `(price_212 ≥ price_108 + Distance_between_orders × Open_order_on_trend)` **ou**
  `(price_212 ≤ price_116 − Distance_between_orders)`.
- **Lote**: `Li_80 == 0` → `Order_lotsize`; senão
  `Order_lotsize × Multiply^Li_80 + Li_80 × Increase`, arredondado.
- **Margem (linha 517)**: `lots < FreeMargin/MarginRequired && Li_80 > 0 ||
  EA_makes_first_order` — ver §10, defeito D3.
- Horário comercial via `f0_6()`; `OrderSend(OP_BUYSTOP, lots, price_212, slippage, 0,0,"cm_EA_TSO",Magic)` — SL/TP zerados.

### SELL (linhas 525–544) — espelhado

`Bid − First_step` (primeira) ou `Bid − Minimum_price_distance`; teto em
`price_124 + Distance_between_orders`; condição espelhada usando `price_132`
(mínima, modo trend) ou `price_124` (máxima).

### RSI (linha 504)

`iRSI(NULL, Timeframe_indicator, RSI_Period, PRICE_CLOSE, 0)` — **barra corrente
(shift 0)**, calculado apenas se `Li_80==0 || Li_84==0`. Gate de 1ª entrada:
buy exige `RSI < 15`, sell exige `RSI > 85` — e somente quando
`Opening_1_order_on_indicators = true` (default: off → 1ª ordem incondicional).

---

## 6. Reposicionamento das pendentes (linhas 559–578)

Para cada direção com pendente existente:

- Alvo: `Ask + First_step` (sem BUYs) ou `Ask + Minimum_price_distance` (com BUYs).
- BUYSTOP é movido (`OrderModify(ticket_100, price_212, 0,0)`) quando — lendo a
  precedência `(&&` mais forte que `||`) — o preço atual da pendente difere do
  alvo por ≥ `Move_step` e as restrições de grade permitem, ou quando não há
  posições / modo trend.
- SELLSTOP espelhado com `Bid`.

Efeito prático: **a pendente persegue o preço**. Se o mercado cai, a buystop
desce junto (sempre a `Minimum_price_distance` do Ask) até encostar no limite
`price_116 − Distance_between_orders` — isto é, nunca viola o espaçamento mínimo
da grade. O `Move_step` evita `OrderModify` a cada tick (histerese).

---

## 7. Trailing stop (linhas 431–454 + `f0_3`, linhas 652–744)

`Trailing_type`:

- `>2` → distância fixa de `Trailing_type` **pontos** do Bid/Ask.
- `2` → último fractal (superior/inferior) do TF configurado ± `Padding`.
- `1` → varredura de até **500 candles**: para BUY, o `iLow − padding` mais
  recente que esteja a pelo menos `STOPLEVEL` abaixo do Bid; para SELL,
  `iHigh + padding` análogo.

Aplicação (BUY, linha 441): o SL candidato `price_188` só é aplicado se

```
price_188 ≥ price_172 + Minimum_trailing_profit×Point     // ≥ média da cesta + lucro mín.
&& price_188 > price_64 + Trailing_step×Point              // avanço mínimo sobre o SL atual
&& (Bid − price_188)/Point > STOPLEVEL                     // distância mínima do Bid
```

SELL (linha 447) — atenção à precedência, é `(A && B) || (C && D)`:

```
(price_188 ≤ price_180 − Minimum_trailing_profit×Point && price_188 < price_64 − Trailing_step×Point)
|| (price_64 == 0 && (price_188 − Ask)/Point > STOPLEVEL)
```

**Assimetria documentada**: BUY exige `price_188 ≥ média + min_profit` mesmo sem
SL; SELL sem SL (`price_64==0`) ganha SL assim que o candidato respeita o
STOPLEVEL, **sem** exigir lucro mínimo sobre a média.

**Origem do defeito relatado** (fechamento indevido de várias posições): o SL
candidato é **um único valor por direção** (extremo de candle/fractal), aplicado
por `OrderModify` a **todas** as posições da direção, e o gatilho de lucro usa o
**preço médio da cesta** (`price_172`/`price_180`) — não o preço da posição.
Consequências:

- Todas as posições da direção convergem para o mesmo nível de SL → um toque de
  preço estoura a cesta inteira simultaneamente.
- Posições de entrada alta em grade profunda podem ter o SL "acima" de sua
  própria entrada apenas porque a média da cesta está em lucro → stop com
  **perda individual** mesmo com trailing "de lucro".

A correção (§4 do plano) mantém trailing **individual por entrada**, com estado
por posição, preservando o modo compatibilidade para comparação.

---

## 8. Rotinas auxiliares

- `f0_0` (747–760): normaliza TF para valores válidos MT4 (1,5,15,30,60,240,1440,10080,43200; 0→`Period()`).
- `f0_4` (763–774): rótulo do TF.
- `f0_5` (777–785): helper de label.
- `f0_6` (788–798): janela de horário; trata 0→24 e virada de dia (`Start>End`).

`init()` também constrói um painel de labels (`Balance`, `Equity`, `FreeMargin`,
`ProfitB/S`, parâmetros) — substituído pelo dashboard React no port.

---

## 9. Proteções existentes

- Elevação automática de distâncias ao `MODE_STOPLEVEL` (init).
- Bloqueio de novas pendentes por direção quando lucro ≤ `−Maximum_allowed_loss`.
- Stop de cesta por direção (`Loss_for_closing`) e fechamento combinado em
  drawdown (`Close_loss_by_drawdown` + `Profit_for_closing_2_directions`).
- Histerese `Move_step` contra modificação excessiva de pendentes.
- Janela de horário (`f0_6`).
- Retry com tratamento de erro em fechamentos (`f0_2`).
- Slippage fixo declarado nos envios.

## 10. Defeitos e ambiguidades identificados

| # | Trecho | Problema | Efeito | Correção proposta |
|---|---|---|---|---|
| D1 | 441 vs 447 | Assimetria BUY×SELL no trailing (SELL sem SL ganha trailing sem exigir lucro mínimo sobre a média) | SELLs entram em trailing "cedo"; comportamento divergente entre direções | No modo corrigido, exigir o mesmo critério nas duas direções; manter o modo compatibilidade reproduzindo a assimetria |
| D2 | 431–454 | SL candidato único por direção + gatilho por média da cesta | Um único nível de SL para toda a cesta → stop em massa; perda individual em posição antiga | Trailing por entrada, estado individual, testes dedicados (spec §4) |
| D3 | 517, 537 | `lots < FreeMargin/MarginRequired && Li_80>0 \|\| EA_makes_first_order` — com `EA_makes_first_order=true` (default) a checagem de margem é **sempre contornada** | EA pode abrir grade sem margem suficiente → rejeições/margin call | Checagem de margem obrigatória no port (spec §3.3) |
| D4 | 505–544 | Condições `A && B \|\| C` dependentes de precedência, com `price_212 != 0.0` fora do parêntese (linha 513–514) | Casos de borda emitem ordem quando `price_212==0`? Na prática o `price_212!=0` protege só o 3º termo | Implementar com parênteses explícitos e testes de caracterização |
| D5 | 330+ | Variáveis locais de descompilação (`price_108`, `ticket_100`…) — MQL4 não garante zero-init de locais | Em teoria lixo de memória; na prática o código se autoprotege com `== 0.0` | No port, inicializar explicitamente; documentar como premissa |
| D6 | 504 | `iRSI(…, shift=0)` usa a barra **corrente** (repinta) | Gate de entrada instável intracandle | Manter por fidelidade; documentar; opção de shift=1 |
| D7 | 586–603 | `f0_2` fecha posições por último preço com retry, mas mistura contagem de pendentes+posições no loop de verificação | Pode iterar mais vezes que o necessário; benigno | Fechamento transacional no simulador |
| D8 | 62–64 | `Gi_unused_312 = (!IsDemo() && !IsTesting())` calculado e **não utilizado** | Provável restrição de licença removida na descompilação | Sem ação |
| D9 | 519–520 | `OrderSend` falha → só `Print`; sucesso → `Comment` "stopped since time is outside of trading hours!" (mensagem incorreta/enganosa) | Log confuso | Log estruturado com motivo real |
| D10 | 441 | Trailing BUY aplica SL candidato igual a todas as posições → posições recém-abertas herdam SL de nível antigo | Posição nova pode nascer já "protegida" por SL abaixo do razoável | Coberto pela correção D2 |

## 11. MQL4 → Gate.io Futures: política de conversão

| MQL4 | Gate.io perpétuos USDT | Decisão do port |
|---|---|---|
| `Point` (5 dígitos = 1e-5) | `tick_size` do contrato (`quanto_multiplier` para tamanho) | Distâncias em "pontos" viram **múltiplos de tick_size**, configurável por contrato em `ConversionPolicy` |
| `Order_lotsize` (lotes) | Tamanho em **contratos** (inteiros) | `contract_size_base` configurável + arredondamento por `order_size_round`/incremento mínimo; nunca interpretar 0.1 como BTC |
| `MODE_TICKVALUE` | PnL por tick = `tick_size / quanto_multiplier` (USDT por contrato) | Calculado por contrato a partir das specs REST |
| `MODE_MARGINREQUIRED` / `AccountFreeMargin` | Margem inicial = nocional/alavancagem; margem de manutenção por tiers | Simulador com margem isolada virtual |
| BUYSTOP/SELLSTOP nativos | Ordens **virtuais** disparadas quando book ticker cruza o trigger (Bid/Ask reais, não last) | `PaperBroker` mantém pendentes e avalia trigger a cada tick |
| OP_BUY+OP_SELL simultâneos (hedge MT4) | Gate.io suporta dual mode; no paper mantemos **entradas individuais** | Lista de `entries` por cesta, não net |
| Swap/Commission MT4 | Funding periódico + maker/taker | Ledger separado de funding e taxas |
| `STOPLEVEL` | Não existe → parâmetro `min_trigger_distance` por contrato (default: 1 tick) | Configurável |
| Janela de horário | Cripto 24/7 | Parâmetro preservado para compatibilidade |
| `Magic`/comentário | — | IDs internos por bot/cesta |

**Premissas registradas**: execução de pendente = preço do trigger (sem slippage
adicional além do configurado); fill total (sem parciais) salvo configuração;
funding aplicado sobre nocional marcado a mercado nos timestamps oficiais.

---

## 12. Resumo executivo para implementação

1. Dois loops de grade independentes (long/short), cada um com **uma pendente
   STOP que persegue o preço** respeitando distâncias e a extrema da grade.
2. Progressão de lote: `base × mult^n + n × inc` por direção.
3. Três modos de saída: cesta por direção (lucro ≥ alvo e ambas as direções
   fora de drawdown), combinada (uma direção em drawdown e lucro somado ≥ alvo),
   e stop de perda por direção.
4. Trailing original é **por direção com gatilho na média da cesta** — causa
   raiz do defeito; port oferece modo compatibilidade (default: desligado) e
   modo corrigido por entrada.
5. Checagens de margem do original são ineficazes por precedência — no port,
   `RiskManager` é obrigatório e independente.
