# PROJETO: THANOS CRYPTO — GATE.IO FUTURES

## PAPEL DA IA

Você é um arquiteto de software sênior, desenvolvedor Python, especialista em sistemas de trading algorítmico, MQL4, mercados futuros, APIs de exchanges e desenvolvimento full-stack.

Sua missão é desenvolver um sistema completo, funcional e auditável chamado **THANOS CRYPTO**, para executar uma adaptação fiel do Expert Advisor original `THANOS~.mq4` em contratos futuros da Gate.io.

O sistema deve utilizar dados reais de mercado, mas realizar todas as operações inicialmente com saldo 100% virtual.

Não quero um protótipo visual, código fictício ou um grid genérico. Quero uma aplicação funcional, com motor de estratégia, execução virtual, persistência em banco, scanner de ativos, gestão de risco, testes e interface de acompanhamento.

**RESTRIÇÃO ABSOLUTA: NÃO UTILIZAR DOCKER, DOCKER COMPOSE OU CONTÊINERES.**

---

# 1. OBJETIVO DO PROJETO

Desenvolver um robô capaz de:

1. Conectar-se à Gate.io e receber dados reais de contratos futuros.
2. Examinar automaticamente vários ativos disponíveis na exchange.
3. Identificar quais ativos são elegíveis para executar a estratégia Thanos.
4. Reproduzir as regras do robô MQL4 original.
5. Abrir e fechar posições exclusivamente virtuais.
6. Operar comprado (Long) e vendido (Short).
7. Trabalhar com múltiplas posições de grid.
8. Controlar progressão de posições, margem, risco e exposição.
9. Implementar trailing stop individual corrigido.
10. Exibir todos os resultados em um dashboard React.
11. Persistir o estado integral das operações em SQLite.
12. Continuar funcionando após reinicializações do servidor Linux.
13. Permitir comparar futuramente seu desempenho com outros robôs.

Inicialmente implementar apenas o Thanos.

Preparar a arquitetura para incorporar o Waka Waka posteriormente, com carteira virtual e métricas independentes.

---

# 2. TECNOLOGIAS OBRIGATÓRIAS

Backend:
- Python 3.12 ou versão estável compatível.
- FastAPI.
- Pydantic.
- SQLAlchemy 2.
- SQLite em modo WAL.
- Alembic para migrações.
- HTTPX para chamadas REST.
- Cliente WebSocket compatível com Gate.io.
- APScheduler ou agendamento assíncrono equivalente.
- Pytest para testes.
- Logs estruturados.

Frontend:
- React.
- TypeScript.
- Vite.
- Tailwind CSS.
- Recharts para gráficos.
- TanStack Query para consultas de dados.

Infraestrutura:
- Linux Ubuntu/Debian.
- Ambiente virtual Python.
- systemd para iniciar e supervisionar os serviços.
- Variáveis de ambiente em arquivo `.env`.
- Sem Docker.
- Sem Kubernetes.
- Sem Redis obrigatório.
- Sem PostgreSQL nesta fase.

Utilizar versões compatíveis e verificar a documentação atual antes de instalar dependências.

---

# 3. ANÁLISE OBRIGATÓRIA DO THANOS ORIGINAL

Localizar e ler integralmente:

`THANOS~.mq4`

Este arquivo é a fonte principal da estratégia.

O código possui características de descompilação. Portanto, nomes genéricos de variáveis, inicializações implícitas e possíveis defeitos devem ser analisados cuidadosamente.

Antes de implementar a estratégia, criar:

`docs/THANOS_ORIGINAL_ANALYSIS.md`

O documento deve conter:

- Explicação completa da estratégia.
- Condições de abertura de ordens BUY e SELL.
- Funcionamento das ordens BUYSTOP e SELLSTOP.
- Regras para primeira entrada.
- Regras para entradas adicionais.
- Distância mínima entre posições.
- Movimentação das ordens pendentes.
- Cálculo dos próximos tamanhos de posição.
- Cálculo dos preços médios.
- Condições de fechamento individual.
- Condições de fechamento coletivo.
- Tratamento de lucro e prejuízo por direção.
- Funcionamento do trailing stop.
- Uso opcional do RSI.
- Proteções existentes.
- Defeitos encontrados.
- Diferenças entre MQL4 e contratos futuros da Gate.io.

Para cada regra relevante, identificar a função ou trecho correspondente do arquivo original.

**Não substituir a estratégia original por uma implementação convencional de grid.**

## 3.1 Parâmetros identificados no código

Preservar os parâmetros originais em uma configuração de compatibilidade, incluindo seus nomes:

```python
Allow_BUY = True
Allow_SELL = True
EA_makes_first_order = True
Open_order_on_trend = False

First_step = 10
Minimum_price_distance = 30
Move_step = 5
Distance_between_orders = 30

Maximum_allowed_loss = 100000.0
Close_loss_by_drawdown = 10.0

Order_lotsize = 0.1
Increase_lotsize_by = 0.0
Multiply_lotsize_by = 1.5
Round_lotsize_to_decimals = 2

Profit_for_closing_2_directions = 10.0
Profit_for_closing_1_direction = 50.0
Auto_calculated_profit = 50
Loss_for_closing = 100000.0

Trailing_type = 1
Trailing_step = 0
Minimum_trailing_profit = 10
Padding_by_fractals_or_candles = 0
Timeframe_fractals_or_candles = 15

Stoploss = 0
Takeprofit = 0

Opening_1_order_on_indicators = False
Oversold_zone = 15
Overbought_zone = 85
RSI_Period = 5
Timeframe_indicator = 0

StartHour = 0
EndHour = 24
Magic = 777
```

Atenção: esses valores representam parâmetros do código MQL4, NÃO configurações automaticamente seguras para operar cripto.

Não usar diretamente `Order_lotsize=0.1` como 0,1 contrato ou 0,1 BTC.

Criar uma camada de conversão baseada em tamanho contratual, multiplicador, incremento mínimo, tick size, margem e valor nocional.

As distâncias em pontos do MetaTrader não devem ser convertidas arbitrariamente em percentuais.

Documentar uma política explícita de conversão por contrato e permitir parametrização por ativo.

## 3.2 Preservar a estratégia de entrada

O arquivo original utiliza ordens pendentes BUYSTOP e SELLSTOP.

O novo sistema deverá simular essas ordens respeitando:

- Preço de ativação.
- Direção da posição.
- Distância da primeira ordem.
- Distância entre ordens subsequentes.
- Reposicionamento de ordens pendentes.
- Restrições para operar a favor ou contra a tendência.
- Estado atual de posições abertas.
- Indicadores, quando habilitados.

Não converter BUYSTOP e SELLSTOP em ordens de mercado sem justificativa e documentação.

Implementar um mecanismo de ordens pendentes virtuais que seja acionado quando os preços reais cruzarem as condições de ativação.

Utilizar preços Bid e Ask para simular execução, não apenas o último preço negociado.

## 3.3 Progressão de posições

O arquivo original contém uma progressão da forma:

```python
next_size = (
    base_size * (multiplier ** open_positions_count)
    + open_positions_count * additive_increment
)
```

Reproduzir essa lógica no modo de compatibilidade, respeitando as regras de arredondamento e tamanho mínimo.

Entretanto, acrescentar uma verificação obrigatória antes de cada ordem:

- Saldo virtual disponível.
- Margem inicial necessária.
- Exposição acumulada.
- Limite máximo por ativo.
- Limite máximo do portfólio.
- Margem de manutenção estimada.
- Risco de liquidação.
- Tamanho contratual.
- Quantidade mínima permitida.

Se a operação ultrapassar os limites, rejeitar e registrar o motivo.

Nunca aumentar automaticamente a margem ou o capital virtual para fazer uma ordem caber.

---

# 4. CORREÇÃO DO TRAILING STOP

O usuário relatou que, na utilização prática do Thanos original, o trailing stop podia provocar fechamento indesejado de várias posições.

Precisamos corrigir esse comportamento.

### Requisitos

Cada entrada virtual deve possuir:

- Identificador exclusivo.
- Ativo.
- Direção.
- Quantidade original.
- Quantidade restante.
- Preço de entrada.
- Horário.
- Stop individual.
- Take-profit individual.
- Estado do trailing.
- Histórico de modificações.

Quando uma entrada atingir seu trailing stop, fechar somente a quantidade virtual correspondente àquela entrada.

Não encerrar outras entradas por engano.

O fechamento coletivo deverá existir separadamente e ocorrer somente quando uma regra explícita de fechamento da cesta for satisfeita.

Importante:

O MQL4 utiliza stops individuais, mas parte dos cálculos de trailing usa o preço médio da direção. Preservar essa distinção e documentar as diferenças entre o código original e o comportamento corrigido.

Criar testes que comprovem:

1. Uma entrada atinge o trailing.
2. A entrada correta é encerrada.
3. As demais continuam abertas.
4. Os preços médios e a margem são recalculados.
5. O encerramento coletivo continua funcionando.
6. Não ocorre fechamento duplicado.

Desabilitar o trailing por padrão no primeiro cenário de compatibilidade, para permitir comparar o comportamento original sem trailing com a versão corrigida.

---

# 5. INTEGRAÇÃO COM GATE.IO

Utilizar exclusivamente interfaces oficiais e documentadas da Gate.io.

Referência:

https://www.gate.com/docs/developers/apiv4/

Antes de programar, verificar os endpoints atuais, a documentação da WebSocket API e as especificações dos contratos.

### Dados necessários

- Contratos futuros disponíveis.
- Símbolos.
- Preço atual.
- Bid e Ask.
- Order book.
- Velas OHLCV.
- Volume.
- Funding rate.
- Tick size.
- Tamanho mínimo de contrato.
- Multiplicador contratual.
- Margem e regras de alavancagem.
- Status de negociação.
- Limites de ordens.

Priorizar contratos perpétuos liquidados em USDT.

Ouro, prata e pares Forex somente deverão ser incluídos se estiverem disponíveis por interfaces oficiais compatíveis com a arquitetura escolhida.

Não assumir que produtos Gate TradFi e futuros perpétuos usam a mesma API.

### Segurança obrigatória

Na primeira fase:

```env
TRADING_MODE=PAPER
ENABLE_LIVE_TRADING=false
INITIAL_VIRTUAL_BALANCE=100
LEVERAGE=2
```

Não criar ordens reais.

Não utilizar endpoints privados de envio de ordens no modo PAPER.

Não exigir chave de API para consultar dados públicos.

Não implementar ativação de operações reais nesta primeira entrega.

---

# 6. CARTEIRA VIRTUAL

Criar uma carteira virtual independente para o Thanos.

Configuração inicial:

- Saldo: US$ 100.
- Alavancagem: 2×.
- Margem: isolada por estratégia/ativo dentro do simulador.
- Direções: Long e Short.
- Limite inicial de margem comprometida: US$ 60.
- Reserva de margem: US$ 40.
- Margem máxima por ativo: US$ 20.
- Máximo de três ativos simultaneamente em negociação.
- Limite diário inicial de perda: US$ 3.
- Limite de drawdown de referência: US$ 15.

Os limites acima são configurações experimentais, editáveis e sujeitos a validação.

Quando o limite de perda diária for atingido, interromper novas entradas até o próximo período configurado.

Definir de maneira explícita se cada limite provoca bloqueio de novas entradas ou encerramento das posições existentes. Não assumir que interromper entradas elimina o risco das posições abertas.

O simulador deve atualizar continuamente:

- Balance.
- Equity.
- Lucro realizado.
- Lucro não realizado.
- Margem utilizada.
- Margem livre.
- Exposição nocional.
- Taxas.
- Funding.
- Drawdown.
- Retorno percentual.
- Risco estimado de liquidação.

Registrar todas as transações em um ledger persistente.

Não confundir lucro realizado com patrimônio total.

---

# 7. SCANNER AUTOMÁTICO DE ATIVOS

Criar um scanner capaz de examinar os contratos elegíveis da Gate.io.

O scanner deve funcionar independentemente do motor Thanos.

### Filtros iniciais

1. Ativo disponível para negociação.
2. Liquidez mínima.
3. Spread máximo.
4. Volume suficiente.
5. Volatilidade adequada.
6. Funding.
7. Risco de tendência prolongada.
8. Requisitos mínimos de contrato compatíveis com o orçamento.
9. Histórico de dados suficiente.
10. Ausência de dados desatualizados.

Criar uma pontuação de adequação de 0 a 100.

Pesos iniciais experimentais:

| Critério | Peso |
|---|---:|
| Comportamento favorável ao grid | 30 |
| Liquidez e spread | 25 |
| Volatilidade controlada | 20 |
| Custos e funding | 15 |
| Risco de tendência prolongada | 10 |

Definir matematicamente cada componente e documentar o cálculo.

Uma pontuação alta não representa probabilidade de lucro.

O scanner deverá selecionar candidatos, mas a abertura de posições dependerá das condições originais da estratégia Thanos e do controle de risco.

### Ativos iniciais

Considerar, quando disponíveis e elegíveis:

- BTC/USDT.
- ETH/USDT.
- SOL/USDT.
- XAU/USDT.
- XAG/USDT.
- Contratos cambiais compatíveis.

Também permitir examinar outros contratos USDT disponíveis.

Não limitar artificialmente a pesquisa a esses cinco exemplos.

### Comportamento

O scanner deve:

- Atualizar periodicamente a lista de ativos.
- Armazenar os resultados.
- Identificar os melhores candidatos.
- Registrar por que cada ativo foi aceito ou rejeitado.
- Permitir filtros manuais.
- Impedir entradas em mercados com dados inválidos.
- Respeitar o máximo de posições simultâneas.

Nunca encerrar automaticamente uma posição existente apenas porque o ativo perdeu sua classificação no scanner.

---

# 8. MOTOR DE EXECUÇÃO VIRTUAL

Desenvolver um simulador de futuros realista.

Ele deverá suportar:

- Ordens virtuais a mercado.
- Ordens pendentes virtuais.
- Long.
- Short.
- Abertura parcial quando aplicável.
- Encerramento parcial.
- Encerramento por cesta.
- Stop-loss.
- Take-profit.
- Trailing stop.
- Cancelamento de ordens pendentes.
- Cálculo de margem.
- Taxas maker e taker.
- Funding.
- Slippage.
- Marcação a mercado.
- Liquidação simulada.

Taxas e funding devem utilizar dados e regras documentados, sempre que disponíveis.

Quando uma taxa real não estiver disponível, utilizar uma premissa configurável e identificá-la claramente como estimativa.

### Dados de mercado

Priorizar WebSocket para dados em tempo real.

Utilizar REST para:

- Consulta inicial.
- Recuperação de dados históricos.
- Verificação de disponibilidade.
- Reconciliacão após desconexões.

Se a conexão WebSocket cair:

1. Registrar o problema.
2. Bloquear novas entradas enquanto os dados estiverem desatualizados.
3. Reconectar.
4. Recuperar eventos e preços necessários.
5. Reconciliar ordens virtuais.
6. Retomar somente após verificar a consistência do estado.

### Integridade

O sistema não pode:

- Abrir uma mesma ordem duas vezes por repetição de evento.
- Criar posição sem registrar no banco.
- Perder o estado das posições após reinício.
- Gerar lucros fictícios por preços inconsistentes.
- Executar uma ordem com dados antigos.
- Usar preços futuros em backtests.
- Considerar uma posição encerrada antes de contabilizar seus custos.

---

# 9. ARQUITETURA DO BACKEND

Separar as responsabilidades.

Estrutura sugerida:

```text
backend/
  app/
    api/
    core/
    database/
    models/
    schemas/
    exchange/
      gate_client.py
      gate_websocket.py
      contracts.py
      market_data.py
    scanner/
      scanner.py
      scoring.py
      filters.py
    strategies/
      base_strategy.py
      thanos/
        strategy.py
        signals.py
        grid.py
        sizing.py
        trailing.py
        basket.py
        config.py
    execution/
      paper_broker.py
      order_manager.py
      portfolio.py
      risk_manager.py
      accounting.py
    analytics/
      metrics.py
      performance.py
      drawdown.py
    services/
  tests/
  requirements.txt
  alembic/
```

O diretório `strategies` deverá permitir adicionar futuramente uma segunda estratégia sem modificar o funcionamento do Thanos.

Não implementar o Waka Waka agora.

---

# 10. BANCO DE DADOS SQLITE

Criar tabelas para:

- Bots.
- Configurações e versões de estratégia.
- Contratos.
- Ativos monitorados.
- Dados de mercado necessários.
- Resultados do scanner.
- Sinais.
- Ordens virtuais.
- Entradas e saídas.
- Posições virtuais.
- Cestas do grid.
- Movimentações financeiras.
- Funding.
- Taxas.
- Histórico da equity.
- Estatísticas por ativo.
- Eventos de risco.
- Logs de execução.
- Eventos de reconexão.
- Auditoria de alterações.

Utilizar migrações Alembic.

Valores monetários e quantidades contratuais devem utilizar precisão decimal adequada. Não depender de números de ponto flutuante binário para contabilidade.

Habilitar WAL e configurar política segura de acesso concorrente.

Criar rotina de backup do SQLite.

---

# 11. FRONTEND REACT

Desenvolver um dashboard profissional, responsivo e funcional.

Identidade visual:
- Dark mode.
- Visual moderno de terminal financeiro.
- Gráficos claros.
- Indicadores de lucro e perda.
- Layout adaptado para desktop e celular.
- Textos em português brasileiro.

## Tela 1 — Dashboard geral

Exibir:

- Estado do Thanos.
- Saldo virtual.
- Equity.
- Lucro realizado.
- Lucro flutuante.
- Resultado líquido.
- Drawdown.
- Margem utilizada.
- Margem disponível.
- Exposição total.
- Quantidade de posições abertas.
- Posições Long e Short.
- Ativos em negociação.
- Última atualização de dados.

Gráfico principal:

Equity e Balance ao longo do tempo.

## Tela 2 — Scanner

Criar tabela com:

- Ativo.
- Preço.
- Variação.
- Volume.
- Spread.
- Volatilidade.
- Funding.
- Pontuação.
- Elegibilidade.
- Motivo de rejeição.
- Situação do robô naquele ativo.

Permitir ordenar, pesquisar e filtrar.

## Tela 3 — Operações

Mostrar:

- Ordens pendentes.
- Posições abertas.
- Histórico de operações.
- Preço de entrada.
- Preço atual.
- Direção.
- Quantidade.
- Margem.
- Resultado líquido.
- Trailing stop.
- Identificador da cesta.
- Horário de abertura.
- Horário de encerramento.

## Tela 4 — Desempenho por ativo

Exibir os resultados individualmente para cada contrato.

Incluir:

- Lucro líquido.
- Número de operações.
- Percentual de acerto.
- Drawdown.
- Maior sequência de perdas.
- Margem máxima utilizada.
- Duração média das operações.
- Lucro por unidade de risco.
- Curva de patrimônio.
- Custos totais.

## Tela 5 — Configurações

Permitir editar com validação:

- Capital virtual.
- Alavancagem.
- Ativos permitidos.
- Número máximo de ativos simultâneos.
- Parâmetros originais do Thanos.
- Multiplicador de posições.
- Distâncias da grade.
- Trailing stop.
- Stop-loss.
- Limites de exposição.
- Critérios do scanner.
- Frequência das atualizações.

Alterações de parâmetros devem ser versionadas e auditadas.

Não permitir alteração silenciosa de posições existentes.

Mudanças de saldo virtual devem ser registradas como movimentos explícitos ou reinicialização de experimento, nunca como lucro.

## Tela 6 — Logs e diagnóstico

Exibir:

- Eventos do robô.
- Conexão com Gate.io.
- Erros.
- Ordens rejeitadas.
- Motivos de bloqueio.
- Alterações de configuração.
- Eventos do scanner.
- Incidentes de risco.

Implementar atualização em tempo real por WebSocket ou SSE.

Não usar dados fictícios para preencher o dashboard em produção.

---

# 12. BACKTEST

Implementar um módulo de backtest que reutilize o mesmo motor de estratégia e as mesmas regras de contabilidade da simulação ao vivo.

Permitir:

- Selecionar ativo.
- Selecionar período.
- Selecionar timeframe.
- Selecionar parâmetros.
- Executar backtest.
- Comparar resultados.
- Salvar relatórios.

Incluir:

- Custos.
- Funding, quando houver dados.
- Slippage.
- Spread.
- Margem.
- Eventos de liquidação.
- Operações pendentes.
- Regras de execução intrabar.

Documentar limitações quando utilizar candles OHLCV sem dados de execução suficientes para conhecer a ordem exata dos eventos dentro do candle.

Separar períodos de calibração e validação.

Evitar otimização excessiva e vazamento de informação futura.

---

# 13. TESTES OBRIGATÓRIOS

Criar testes automatizados para:

1. Abertura BUYSTOP.
2. Abertura SELLSTOP.
3. Primeira entrada.
4. Entradas adicionais.
5. Progressão de tamanho.
6. Distância entre ordens.
7. Reposicionamento de pendentes.
8. RSI ativado e desativado.
9. Fechamento por lucro da direção.
10. Fechamento coletivo.
11. Fechamento individual via trailing.
12. Trailing sem afetar outras entradas.
13. Rejeição por margem insuficiente.
14. Bloqueio de exposição excessiva.
15. Limite de perda diária.
16. Reinicialização durante operação.
17. Recuperação de ordens virtuais.
18. Desconexão da Gate.io.
19. Dados de mercado desatualizados.
20. Contabilidade de taxas.
21. Contabilidade de funding.
22. Drawdown sobre a equity.
23. Long e Short simultâneos em simulação.
24. Scanner com ativos inelegíveis.
25. Integridade e idempotência das operações.

Criar fixtures determinísticas de preços e resultados esperados.

Quando houver ambiguidades na tradução do código original, registrar a decisão e construir testes de caracterização que permitam comparar a implementação Python com o comportamento inferido do MQL4.

---

# 14. EXECUÇÃO NO LINUX

Criar scripts:

```text
scripts/install.sh
scripts/start_backend.sh
scripts/start_frontend.sh
scripts/run_tests.sh
scripts/backup_database.sh
```

Criar unidades systemd para os serviços necessários.

A aplicação deverá:

- Iniciar após reinicialização do Linux.
- Reiniciar automaticamente em caso de falha.
- Registrar logs no journald.
- Utilizar usuário Linux sem privilégios administrativos.
- Ter permissões adequadas no diretório do banco.
- Evitar instâncias duplicadas do motor de trading.
- Recuperar o estado sem recriar ordens já existentes.

Criar documentação de instalação do zero.

Não instalar Docker.

Não criar `docker-compose.yml`.

Não depender de serviços pagos.

---

# 15. ORGANIZAÇÃO E DOCUMENTAÇÃO

Criar os seguintes documentos:

```text
docs/
  ARCHITECTURE.md
  THANOS_ORIGINAL_ANALYSIS.md
  STRATEGY_PORTING.md
  GATE_API_INTEGRATION.md
  SCANNER_RULES.md
  PAPER_TRADING.md
  RISK_MANAGEMENT.md
  DATABASE.md
  BACKTEST.md
  TEST_PLAN.md
  DEPLOY_LINUX.md
  IMPLEMENTATION_PLAN.md
  PROGRESS.md
  KNOWN_LIMITATIONS.md
```

Antes da implementação, preparar `IMPLEMENTATION_PLAN.md` com fases, requisitos, dependências e critérios de aceite.

Atualizar `PROGRESS.md` conforme as tarefas forem concluídas.

Não afirmar que algo está funcional sem realizar o teste correspondente.

---

# 16. ORDEM DE IMPLEMENTAÇÃO

Executar nesta sequência:

**Fase 1 — Auditoria do MQL4**
- Analisar integralmente o Thanos.
- Documentar comportamento.
- Identificar ambiguidades e defeitos.
- Definir casos de teste da estratégia.

**Fase 2 — Estrutura do sistema**
- Criar backend FastAPI.
- Criar banco SQLite.
- Criar migrações.
- Criar estrutura React.
- Configurar variáveis de ambiente.

**Fase 3 — Gate.io**
- Implementar cliente REST.
- Implementar WebSocket.
- Coletar contratos, preços e candles.
- Validar precisão e disponibilidade dos dados.

**Fase 4 — Simulador**
- Criar carteira virtual.
- Implementar ordens.
- Implementar contabilidade.
- Implementar margem e gestão de risco.

**Fase 5 — Thanos**
- Implementar sinais.
- Implementar ordens pendentes.
- Implementar progressão do grid.
- Implementar cálculo de lucro por direção.
- Implementar fechamento coletivo.
- Implementar trailing individual corrigido.
- Validar contra os casos de teste MQL4.

**Fase 6 — Scanner**
- Examinar contratos.
- Calcular indicadores.
- Classificar ativos.
- Selecionar candidatos.
- Integrar com o Thanos.

**Fase 7 — Dashboard**
- Dashboard geral.
- Scanner.
- Posições.
- Histórico.
- Desempenho.
- Configurações.
- Logs.

**Fase 8 — Testes e backtest**
- Testar regras.
- Validar contabilidade.
- Executar backtests.
- Corrigir erros.
- Avaliar risco.

**Fase 9 — Linux**
- Preparar systemd.
- Testar reinicialização.
- Testar recuperação do banco.
- Testar continuidade da simulação.
- Validar todos os serviços.

---

# 17. CRITÉRIOS DE ACEITE

O projeto somente poderá ser considerado concluído quando:

- O código original tiver sido analisado e documentado.
- O sistema iniciar corretamente no Linux sem Docker.
- O backend funcionar.
- O SQLite persistir as operações.
- O frontend consumir dados reais do backend.
- A integração com dados públicos da Gate.io funcionar.
- O scanner listar e avaliar contratos elegíveis.
- O Thanos gerar ordens virtuais seguindo suas regras.
- As ordens utilizarem preços reais de mercado.
- As posições respeitarem saldo, margem e exposição.
- O saldo virtual inicial for US$ 100.
- A alavancagem de referência for 2×.
- Long e Short funcionarem.
- O trailing individual não fechar entradas indevidas.
- O fechamento por cesta funcionar.
- Os custos serem contabilizados.
- O patrimônio refletir lucros e perdas flutuantes.
- O servidor recuperar o estado após reinicialização.
- Todos os testes críticos passarem.
- Nenhuma ordem real for enviada.
- Os relatórios documentarem riscos e limitações.

---

# 18. INSTRUÇÕES FINAIS

Não quero apenas um planejamento.

Quero que você implemente progressivamente a aplicação dentro deste workspace.

Comece verificando os arquivos existentes e lendo integralmente `THANOS~.mq4`.

Depois produza a documentação de análise e o plano de implementação.

Em seguida, execute as fases em ordem, criando o código real e realizando os testes.

Não substitua lógica complexa por implementações simplificadas sem registrar a diferença.

Quando encontrar um problema no código original, documente:

1. O comportamento encontrado.
2. O motivo técnico do problema.
3. O efeito sobre o trading.
4. A correção proposta.
5. O teste necessário para validar a correção.

Preserve uma implementação de compatibilidade com a estratégia original sempre que possível, separando as correções de segurança e adaptações para cripto.

Não trate resultados simulados como resultados de uma conta real.

Não utilize dados inventados nos relatórios de desempenho.

Ao concluir cada fase, atualize `PROGRESS.md`, apresente os testes executados, o resultado obtido, os arquivos criados e eventuais limitações.

**PRIORIDADE PRINCIPAL: reproduzir fielmente a estratégia Thanos, executar uma simulação confiável com preços reais da Gate.io e permitir a análise transparente dos resultados em um dashboard React.**