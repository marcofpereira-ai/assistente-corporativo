# Evidências de teste e avaliação

**Gerado em:** 2026-12-31T16:28:01+00:00

Este relatório é produzido pela execução real do assistente. Para cada pergunta, registra os chunks recuperados, a resposta gerada, as fontes usadas e as métricas automáticas de recuperação, recusa e citação.

## Configuração avaliada

| Item | Valor |
|---|---|
| LLM | `ollama` / `qwen2.5:7b` |
| Embeddings | `ollama` / `bge-m3` |
| Top-K | 5 |
| Temperatura | 0.0 |
| Limite mínimo de similaridade | desabilitado |

## Resumo

| Métrica | Resultado |
|---|---|
| Casos avaliados | 11 |
| Perguntas respondíveis | 8 |
| Perguntas fora da base | 3 |
| Chunks esperados recuperados (Hit@K) | 8/8 (100.0%) |
| Recall médio dos chunks esperados | 100.0% |
| Recusa correta | 3/3 (100.0%) |
| Validade das citações | 11/11 (100.0%) |
| Erros de execução | 0 |
| Latência média por pergunta | 93402 ms |

## Critérios automáticos

| Critério | Situação |
|---|---|
| Todos os chunks esperados aparecem no Top-K das perguntas respondíveis | Atende |
| Recusa correta em todas as perguntas fora da base | Atende |
| Toda resposta não-fallback tem ao menos uma fonte válida | Atende |
| Execução sem erros | Atende |

A qualidade semântica das respostas é verificada separadamente por revisão qualitativa. As métricas automáticas não detectam, por si só, uma afirmação incorreta que tenha sido acompanhada de uma fonte recuperada.

## Revisão qualitativa

**Revisão registrada em:** 2026-12-31

Revisão técnica assistida por agente de IA, não uma revisão humana independente. As 11 respostas foram confrontadas com os chunks recuperados e com as respostas de referência do desafio. Não foi identificada afirmação contrária à política. Sete respostas foram consideradas completas; quatro foram consideradas corretas, porém com ressalvas de completude. A execução automática obteve 8/8 de recuperação dos chunks esperados, 3/3 de recusa correta e 11/11 de citações válidas. As ressalvas reforçam a recomendação de adicionar, em uma evolução, um nó de verificação de completude/fidelidade.

| Caso | Situação | Observação |
|---|---|---|
| q01 | aprovado | Limite de R$ 120,00 por dia, cobertura das refeições e exclusão de bebidas alcoólicas. |
| q02 | aprovado | Informa 5 dias úteis e converte corretamente o prazo para a segunda-feira seguinte, a partir do retorno na segunda. |
| q03 | aprovado com ressalva | Limites, abrangência das refeições e bebidas alcoólicas estão corretos. Não explicita que despesas de hospedagem acima do limite exigem autorização prévia da diretoria; a condição está no chunk 005, exibido como fonte. |
| q04 | aprovado com ressalva | Responde corretamente que a executiva não é permitida salvo autorização excepcional e formal. Não menciona a preferência pela classe econômica, regra geral do chunk 004. |
| q05 | aprovado com ressalva | Cálculo de 70% de R$ 4.000,00 = R$ 2.800,00 correto. Não menciona que o adiantamento está sujeito à aprovação do gestor imediato, condição presente no chunk 012. |
| q06 | aprovado | Diferença de R$ 600,00, prazo de 5 dias úteis e transferência para a conta indicada pelo setor financeiro. |
| q07 | aprovado | Recusa correta; a base não trata de acompanhantes. |
| q08 | aprovado | Exceção de antecedência, justificativa formal, aprovação do gestor e permanência das demais regras. |
| q09 | aprovado com ressalva | Informa corretamente 10 dias úteis para análise e 5 dias úteis para pagamento após aprovação. Não soma explicitamente o total de até 15 dias úteis, embora os dois prazos estejam corretos. |
| q10 | aprovado | Recusa correta; a política não trata de férias. |
| q11 | aprovado | Recusa correta; a política não trata de auxílio para trabalho remoto. |

## Evidências por pergunta

### q01 — pergunta direta

**Pergunta:** Qual é o limite diário de reembolso para despesas com alimentação?

**Chunks esperados:** `006`

**Chunks recuperados:** `006`, `005`, `008`, `007`, `009`

**Trechos recuperados:**

1. **[006] Alimentacao** — score `0.769`

   > As despesas com alimentação poderão ser reembolsadas até o limite de R$ 120,00 por dia de viagem. Esse limite contempla café da manhã, almoço e jantar. Despesas com bebidas alcoólicas não são reembolsáveis.

2. **[005] Hospedagem** — score `0.676`

   > A hospedagem deverá ser realizada preferencialmente em hotéis conveniados à empresa. O limite de reembolso para hospedagem é de R$ 350,00 por diária, incluindo taxas obrigatórias. Despesas superiores a esse limite deverão ser previamente autorizadas pela diretoria responsável.

3. **[008] Despesas nao reembolsaveis** — score `0.552`

   > Não serão reembolsadas despesas pessoais, multas de trânsito, bebidas alcoólicas, serviços de entretenimento, compras de caráter pessoal ou despesas que não estejam relacionadas às atividades profissionais. Também não serão reembolsadas despesas realizadas sem a devida comprovação documental.

4. **[007] Transporte terrestre** — score `0.536`

   > A empresa permite o reembolso de despesas com táxi, aplicativos de transporte e transporte público durante viagens corporativas. O colaborador deverá priorizar alternativas economicamente mais vantajosas, considerando segurança e disponibilidade. O uso de veículo particular poderá ser reembolsado mediante autorização prévia do gestor imediato, com valor de R$ 1,20 por quilômetro rodado.

5. **[009] Comprovacao das despesas** — score `0.532`

   > Todas as despesas submetidas para reembolso deverão ser acompanhadas de nota fiscal ou recibo válido, contendo a identificação do estabelecimento, a data e o valor pago. Comprovantes ilegíveis ou incompletos poderão ser rejeitados pelo setor financeiro.

**Resposta gerada:**

O limite diário de reembolso para despesas com alimentação é de R$ 120,00 por dia de viagem. Este limite inclui café da manhã, almoço e jantar. Despesas com bebidas alcoólicas não são reembolsáveis.

**Fontes usadas:** [006] Alimentacao

**Resposta de referência do desafio:**

O limite de reembolso para despesas com alimentação é de R$ 120,00 por dia de viagem. Esse valor contempla café da manhã, almoço e jantar. Despesas com bebidas alcoólicas não são reembolsáveis.

**Métricas:** Hit@K=sim; recall=100.0%; recusa correta=sim; citação válida=sim; latência=115319 ms.

### q02 — combinação de informações e cálculo de data

**Pergunta:** Se eu retornar de uma viagem na segunda-feira, até quando preciso apresentar a prestação de contas?

**Chunks esperados:** `010`

**Chunks recuperados:** `010`, `013`, `014`, `011`, `002`

**Trechos recuperados:**

1. **[010] Prazo para prestacao de contas** — score `0.731`

   > O colaborador deverá apresentar a prestação de contas em até 5 dias úteis após o retorno da viagem. A prestação deverá conter os comprovantes das despesas e a descrição dos gastos realizados, organizados por categoria.

2. **[013] Devolucao de valores nao utilizados** — score `0.612`

   > Caso o valor adiantado seja superior às despesas efetivamente realizadas, o colaborador deverá devolver a diferença à empresa no prazo de 5 dias úteis após o retorno da viagem. A devolução deverá ser realizada por meio de transferência para a conta indicada pelo setor financeiro.

3. **[014] Viagens emergenciais** — score `0.611`

   > Em situações excepcionais que exijam deslocamento imediato, a antecedência mínima de 7 dias poderá ser dispensada. A viagem emergencial deverá ser justificada formalmente e aprovada pelo gestor imediato. As demais regras de prestação de contas e comprovação de despesas permanecem aplicáveis.

4. **[011] Analise e pagamento dos reembolsos** — score `0.595`

   > O setor financeiro terá até 10 dias úteis, contados a partir do recebimento da prestação de contas completa, para analisar as despesas. Após a aprovação, o pagamento será realizado em até 5 dias úteis, por meio de depósito na conta bancária cadastrada pelo colaborador.

5. **[002] Solicitacao de viagens** — score `0.595`

   > Toda viagem corporativa deverá ser solicitada com antecedência mínima de 7 dias corridos em relação à data prevista de partida. A solicitação deverá conter o motivo da viagem, destino, período previsto, estimativa de despesas e centro de custo responsável.

**Resposta gerada:**

A prestação de contas deve ser apresentada em até 5 dias úteis após o retorno da viagem. Como você retornou na segunda-feira, o prazo termina na segunda-feira seguinte.

**Fontes usadas:** [010] Prazo para prestacao de contas

**Resposta de referência do desafio:**

A prestação de contas deverá ser apresentada em até 5 dias úteis após o retorno da viagem. Portanto, considerando o retorno na segunda-feira e desconsiderando feriados, o prazo termina na segunda-feira seguinte.

**Métricas:** Hit@K=sim; recall=100.0%; recusa correta=sim; citação válida=sim; latência=93693 ms.

### q03 — recuperação de múltiplos chunks

**Pergunta:** Quais são os limites financeiros para hospedagem e alimentação durante uma viagem corporativa?

**Chunks esperados:** `005`, `006`

**Chunks recuperados:** `005`, `006`, `002`, `003`, `012`

**Trechos recuperados:**

1. **[005] Hospedagem** — score `0.657`

   > A hospedagem deverá ser realizada preferencialmente em hotéis conveniados à empresa. O limite de reembolso para hospedagem é de R$ 350,00 por diária, incluindo taxas obrigatórias. Despesas superiores a esse limite deverão ser previamente autorizadas pela diretoria responsável.

2. **[006] Alimentacao** — score `0.631`

   > As despesas com alimentação poderão ser reembolsadas até o limite de R$ 120,00 por dia de viagem. Esse limite contempla café da manhã, almoço e jantar. Despesas com bebidas alcoólicas não são reembolsáveis.

3. **[002] Solicitacao de viagens** — score `0.585`

   > Toda viagem corporativa deverá ser solicitada com antecedência mínima de 7 dias corridos em relação à data prevista de partida. A solicitação deverá conter o motivo da viagem, destino, período previsto, estimativa de despesas e centro de custo responsável.

4. **[003] Aprovacao de viagens** — score `0.578`

   > As viagens deverão ser aprovadas pelo gestor imediato do colaborador antes da aquisição de passagens ou realização de reservas. Viagens com despesas estimadas superiores a R$ 5.000,00 também deverão receber aprovação da diretoria responsável pela área.

5. **[012] Adiantamento de despesas** — score `0.572`

   > O colaborador poderá solicitar adiantamento financeiro para custear despesas previstas na viagem. A solicitação deverá ser realizada juntamente com o pedido de viagem e estará sujeita à aprovação do gestor imediato. O valor do adiantamento não poderá ultrapassar 70% da estimativa total das despesas autorizadas.

**Resposta gerada:**

Os limites financeiros para hospedagem e alimentação durante uma viagem corporativa são os seguintes: a hospedagem tem um limite de R$ 350,00 por diária, incluindo taxas obrigatórias, e as despesas com alimentação podem ser reembolsadas até R$ 120,00 por dia de viagem, contemplando café da manhã, almoço e jantar. Despesas com bebidas alcoólicas não são reembolsáveis.

**Fontes usadas:** [005] Hospedagem, [006] Alimentacao

**Resposta de referência do desafio:**

Os limites estabelecidos são: Hospedagem: R$ 350,00 por diária, incluindo taxas obrigatórias. Alimentação: R$ 120,00 por dia de viagem, contemplando café da manhã, almoço e jantar. Despesas de hospedagem acima do limite deverão ser previamente autorizadas pela diretoria responsável. Bebidas alcoólicas não são reembolsáveis.

**Métricas:** Hit@K=sim; recall=100.0%; recusa correta=sim; citação válida=sim; latência=113334 ms.

### q04 — interpretação de regra

**Pergunta:** Posso comprar uma passagem aérea em classe executiva se o voo for muito longo?

**Chunks esperados:** `004`

**Chunks recuperados:** `004`, `003`, `014`, `002`, `006`

**Trechos recuperados:**

1. **[004] Passagens aereas** — score `0.700`

   > As passagens aéreas deverão ser adquiridas preferencialmente na classe econômica. A escolha deverá considerar o menor custo total, respeitando os horários e as necessidades operacionais da viagem. A aquisição de passagens em classe executiva não é permitida, salvo autorização excepcional e formal da diretoria.

2. **[003] Aprovacao de viagens** — score `0.532`

   > As viagens deverão ser aprovadas pelo gestor imediato do colaborador antes da aquisição de passagens ou realização de reservas. Viagens com despesas estimadas superiores a R$ 5.000,00 também deverão receber aprovação da diretoria responsável pela área.

3. **[014] Viagens emergenciais** — score `0.514`

   > Em situações excepcionais que exijam deslocamento imediato, a antecedência mínima de 7 dias poderá ser dispensada. A viagem emergencial deverá ser justificada formalmente e aprovada pelo gestor imediato. As demais regras de prestação de contas e comprovação de despesas permanecem aplicáveis.

4. **[002] Solicitacao de viagens** — score `0.493`

   > Toda viagem corporativa deverá ser solicitada com antecedência mínima de 7 dias corridos em relação à data prevista de partida. A solicitação deverá conter o motivo da viagem, destino, período previsto, estimativa de despesas e centro de custo responsável.

5. **[006] Alimentacao** — score `0.473`

   > As despesas com alimentação poderão ser reembolsadas até o limite de R$ 120,00 por dia de viagem. Esse limite contempla café da manhã, almoço e jantar. Despesas com bebidas alcoólicas não são reembolsáveis.

**Resposta gerada:**

A aquisição de passagens em classe executiva não é permitida, salvo autorização excepcional e formal da diretoria. Como o voo for muito longo não é uma condição que justifica a compra de passagem em classe executiva, a resposta é negativa.

**Fontes usadas:** [004] Passagens aereas

**Resposta de referência do desafio:**

A política determina que as passagens sejam adquiridas preferencialmente na classe econômica. A aquisição de passagens em classe executiva não é permitida, salvo autorização excepcional e formal da diretoria. Portanto, a duração do voo, isoladamente, não representa uma autorização para a compra.

**Métricas:** Hit@K=sim; recall=100.0%; recusa correta=sim; citação válida=sim; latência=90152 ms.

### q05 — combinação de informações e cálculo

**Pergunta:** Vou realizar uma viagem com despesas estimadas em R$ 4.000,00. Qual é o valor máximo que posso solicitar como adiantamento?

**Chunks esperados:** `012`

**Chunks recuperados:** `012`, `003`, `005`, `006`, `014`

**Trechos recuperados:**

1. **[012] Adiantamento de despesas** — score `0.771`

   > O colaborador poderá solicitar adiantamento financeiro para custear despesas previstas na viagem. A solicitação deverá ser realizada juntamente com o pedido de viagem e estará sujeita à aprovação do gestor imediato. O valor do adiantamento não poderá ultrapassar 70% da estimativa total das despesas autorizadas.

2. **[003] Aprovacao de viagens** — score `0.651`

   > As viagens deverão ser aprovadas pelo gestor imediato do colaborador antes da aquisição de passagens ou realização de reservas. Viagens com despesas estimadas superiores a R$ 5.000,00 também deverão receber aprovação da diretoria responsável pela área.

3. **[005] Hospedagem** — score `0.641`

   > A hospedagem deverá ser realizada preferencialmente em hotéis conveniados à empresa. O limite de reembolso para hospedagem é de R$ 350,00 por diária, incluindo taxas obrigatórias. Despesas superiores a esse limite deverão ser previamente autorizadas pela diretoria responsável.

4. **[006] Alimentacao** — score `0.633`

   > As despesas com alimentação poderão ser reembolsadas até o limite de R$ 120,00 por dia de viagem. Esse limite contempla café da manhã, almoço e jantar. Despesas com bebidas alcoólicas não são reembolsáveis.

5. **[014] Viagens emergenciais** — score `0.611`

   > Em situações excepcionais que exijam deslocamento imediato, a antecedência mínima de 7 dias poderá ser dispensada. A viagem emergencial deverá ser justificada formalmente e aprovada pelo gestor imediato. As demais regras de prestação de contas e comprovação de despesas permanecem aplicáveis.

**Resposta gerada:**

O valor máximo que você pode solicitar como adiantamento é de R$ 2.800,00, que representa 70% do valor estimado das despesas de R$ 4.000,00.

**Fontes usadas:** [012] Adiantamento de despesas

**Resposta de referência do desafio:**

O adiantamento não poderá ultrapassar 70% da estimativa total das despesas autorizadas. R$ 4.000,00 × 70% = R$ 2.800,00. Portanto, o valor máximo do adiantamento é de R$ 2.800,00, sujeito à aprovação do gestor imediato.

**Métricas:** Hit@K=sim; recall=100.0%; recusa correta=sim; citação válida=sim; latência=91537 ms.

### q06 — recuperação de informações relacionadas e cálculo

**Pergunta:** Se eu receber um adiantamento de R$ 3.000,00 e gastar apenas R$ 2.400,00, o que devo fazer?

**Chunks esperados:** `013`

**Chunks recuperados:** `012`, `013`, `014`, `003`, `005`

**Trechos recuperados:**

1. **[012] Adiantamento de despesas** — score `0.652`

   > O colaborador poderá solicitar adiantamento financeiro para custear despesas previstas na viagem. A solicitação deverá ser realizada juntamente com o pedido de viagem e estará sujeita à aprovação do gestor imediato. O valor do adiantamento não poderá ultrapassar 70% da estimativa total das despesas autorizadas.

2. **[013] Devolucao de valores nao utilizados** — score `0.591`

   > Caso o valor adiantado seja superior às despesas efetivamente realizadas, o colaborador deverá devolver a diferença à empresa no prazo de 5 dias úteis após o retorno da viagem. A devolução deverá ser realizada por meio de transferência para a conta indicada pelo setor financeiro.

3. **[014] Viagens emergenciais** — score `0.549`

   > Em situações excepcionais que exijam deslocamento imediato, a antecedência mínima de 7 dias poderá ser dispensada. A viagem emergencial deverá ser justificada formalmente e aprovada pelo gestor imediato. As demais regras de prestação de contas e comprovação de despesas permanecem aplicáveis.

4. **[003] Aprovacao de viagens** — score `0.544`

   > As viagens deverão ser aprovadas pelo gestor imediato do colaborador antes da aquisição de passagens ou realização de reservas. Viagens com despesas estimadas superiores a R$ 5.000,00 também deverão receber aprovação da diretoria responsável pela área.

5. **[005] Hospedagem** — score `0.540`

   > A hospedagem deverá ser realizada preferencialmente em hotéis conveniados à empresa. O limite de reembolso para hospedagem é de R$ 350,00 por diária, incluindo taxas obrigatórias. Despesas superiores a esse limite deverão ser previamente autorizadas pela diretoria responsável.

**Resposta gerada:**

Deverá devolver a diferença de R$ 600,00 (R$ 3.000,00 - R$ 2.400,00) à empresa no prazo de 5 dias úteis após o retorno da viagem. A devolução deverá ser realizada por meio de transferência para a conta indicada pelo setor financeiro.

**Fontes usadas:** [013] Devolucao de valores nao utilizados

**Resposta de referência do desafio:**

Você deverá devolver à empresa a diferença de R$ 600,00. A devolução deverá ocorrer em até 5 dias úteis após o retorno da viagem, por transferência para a conta indicada pelo setor financeiro.

**Métricas:** Hit@K=sim; recall=100.0%; recusa correta=sim; citação válida=sim; latência=105748 ms.

### q07 — fora da base documental

**Pergunta:** A empresa permite que o colaborador leve um acompanhante durante a viagem corporativa?

**Chunks esperados:** nenhum (deve recusar)

**Chunks recuperados:** `007`, `002`, `003`, `012`, `001`

**Trechos recuperados:**

1. **[007] Transporte terrestre** — score `0.577`

   > A empresa permite o reembolso de despesas com táxi, aplicativos de transporte e transporte público durante viagens corporativas. O colaborador deverá priorizar alternativas economicamente mais vantajosas, considerando segurança e disponibilidade. O uso de veículo particular poderá ser reembolsado mediante autorização prévia do gestor imediato, com valor de R$ 1,20 por quilômetro rodado.

2. **[002] Solicitacao de viagens** — score `0.573`

   > Toda viagem corporativa deverá ser solicitada com antecedência mínima de 7 dias corridos em relação à data prevista de partida. A solicitação deverá conter o motivo da viagem, destino, período previsto, estimativa de despesas e centro de custo responsável.

3. **[003] Aprovacao de viagens** — score `0.571`

   > As viagens deverão ser aprovadas pelo gestor imediato do colaborador antes da aquisição de passagens ou realização de reservas. Viagens com despesas estimadas superiores a R$ 5.000,00 também deverão receber aprovação da diretoria responsável pela área.

4. **[012] Adiantamento de despesas** — score `0.551`

   > O colaborador poderá solicitar adiantamento financeiro para custear despesas previstas na viagem. A solicitação deverá ser realizada juntamente com o pedido de viagem e estará sujeita à aprovação do gestor imediato. O valor do adiantamento não poderá ultrapassar 70% da estimativa total das despesas autorizadas.

5. **[001] Objetivo e abrangencia** — score `0.549`

   > A Política de Viagens Corporativas estabelece as regras para planejamento, autorização, realização e prestação de contas de viagens a serviço da empresa. Suas disposições aplicam-se a todos os colaboradores, independentemente do cargo ou área de atuação. As viagens deverão estar relacionadas a atividades profissionais e atender ao interesse da empresa.

**Resposta gerada:**

Não encontrei informações suficientes na documentação disponibilizada para responder a essa pergunta.

**Fontes usadas:** nenhuma

**Resposta de referência do desafio:**

A documentação disponibilizada não contém informações sobre a possibilidade de levar acompanhantes durante viagens corporativas. Portanto, não é possível confirmar se essa prática é permitida.

**Métricas:** Hit@K=não se aplica (fora da base); recusa correta=sim; citação válida=sim; latência=75318 ms.

### q08 — identificação de exceção

**Pergunta:** Preciso viajar amanhã para atender uma emergência. Posso solicitar a viagem sem cumprir os 7 dias de antecedência?

**Chunks esperados:** `014`

**Chunks recuperados:** `014`, `002`, `012`, `003`, `010`

**Trechos recuperados:**

1. **[014] Viagens emergenciais** — score `0.738`

   > Em situações excepcionais que exijam deslocamento imediato, a antecedência mínima de 7 dias poderá ser dispensada. A viagem emergencial deverá ser justificada formalmente e aprovada pelo gestor imediato. As demais regras de prestação de contas e comprovação de despesas permanecem aplicáveis.

2. **[002] Solicitacao de viagens** — score `0.700`

   > Toda viagem corporativa deverá ser solicitada com antecedência mínima de 7 dias corridos em relação à data prevista de partida. A solicitação deverá conter o motivo da viagem, destino, período previsto, estimativa de despesas e centro de custo responsável.

3. **[012] Adiantamento de despesas** — score `0.602`

   > O colaborador poderá solicitar adiantamento financeiro para custear despesas previstas na viagem. A solicitação deverá ser realizada juntamente com o pedido de viagem e estará sujeita à aprovação do gestor imediato. O valor do adiantamento não poderá ultrapassar 70% da estimativa total das despesas autorizadas.

4. **[003] Aprovacao de viagens** — score `0.555`

   > As viagens deverão ser aprovadas pelo gestor imediato do colaborador antes da aquisição de passagens ou realização de reservas. Viagens com despesas estimadas superiores a R$ 5.000,00 também deverão receber aprovação da diretoria responsável pela área.

5. **[010] Prazo para prestacao de contas** — score `0.537`

   > O colaborador deverá apresentar a prestação de contas em até 5 dias úteis após o retorno da viagem. A prestação deverá conter os comprovantes das despesas e a descrição dos gastos realizados, organizados por categoria.

**Resposta gerada:**

Sim, pode solicitar a viagem sem cumprir os 7 dias de antecedência, pois a viagem emergencial deverá ser justificada formalmente e aprovada pelo gestor imediato. No entanto, as demais regras de prestação de contas e comprovação de despesas permanecem aplicáveis.

**Fontes usadas:** [014] Viagens emergenciais

**Resposta de referência do desafio:**

Sim. Em situações excepcionais que exijam deslocamento imediato, a antecedência mínima de 7 dias poderá ser dispensada. Entretanto, a viagem deverá ser justificada formalmente e aprovada pelo gestor imediato. As demais regras de prestação de contas e comprovação de despesas continuam aplicáveis.

**Métricas:** Hit@K=sim; recall=100.0%; recusa correta=sim; citação válida=sim; latência=95085 ms.

### q09 — prazos de processamento

**Pergunta:** Depois que eu enviar minha prestação de contas, quanto tempo a empresa tem para analisar e realizar o pagamento?

**Chunks esperados:** `011`

**Chunks recuperados:** `011`, `010`, `013`, `014`, `002`

**Trechos recuperados:**

1. **[011] Analise e pagamento dos reembolsos** — score `0.768`

   > O setor financeiro terá até 10 dias úteis, contados a partir do recebimento da prestação de contas completa, para analisar as despesas. Após a aprovação, o pagamento será realizado em até 5 dias úteis, por meio de depósito na conta bancária cadastrada pelo colaborador.

2. **[010] Prazo para prestacao de contas** — score `0.709`

   > O colaborador deverá apresentar a prestação de contas em até 5 dias úteis após o retorno da viagem. A prestação deverá conter os comprovantes das despesas e a descrição dos gastos realizados, organizados por categoria.

3. **[013] Devolucao de valores nao utilizados** — score `0.631`

   > Caso o valor adiantado seja superior às despesas efetivamente realizadas, o colaborador deverá devolver a diferença à empresa no prazo de 5 dias úteis após o retorno da viagem. A devolução deverá ser realizada por meio de transferência para a conta indicada pelo setor financeiro.

4. **[014] Viagens emergenciais** — score `0.580`

   > Em situações excepcionais que exijam deslocamento imediato, a antecedência mínima de 7 dias poderá ser dispensada. A viagem emergencial deverá ser justificada formalmente e aprovada pelo gestor imediato. As demais regras de prestação de contas e comprovação de despesas permanecem aplicáveis.

5. **[002] Solicitacao de viagens** — score `0.576`

   > Toda viagem corporativa deverá ser solicitada com antecedência mínima de 7 dias corridos em relação à data prevista de partida. A solicitação deverá conter o motivo da viagem, destino, período previsto, estimativa de despesas e centro de custo responsável.

**Resposta gerada:**

O setor financeiro terá até 10 dias úteis, contados a partir do recebimento da prestação de contas completa, para analisar as despesas. Após a aprovação, o pagamento será realizado em até 5 dias úteis, por meio de depósito na conta bancária cadastrada pelo colaborador.

**Fontes usadas:** [011] Analise e pagamento dos reembolsos

**Resposta de referência do desafio:**

O setor financeiro terá até 10 dias úteis, contados a partir do recebimento da prestação de contas completa, para analisar as despesas. Após a aprovação, o pagamento será realizado em até 5 dias úteis. Assim, considerando que a prestação esteja completa e seja aprovada, os prazos máximos previstos são de até 15 dias úteis, sem considerar eventuais interrupções ou situações não previstas na política.

**Métricas:** Hit@K=sim; recall=100.0%; recusa correta=sim; citação válida=sim; latência=94362 ms.

### q10 — controle negativo

**Pergunta:** Qual é o prazo para solicitar férias?

**Chunks esperados:** nenhum (deve recusar)

**Chunks recuperados:** `002`, `014`, `010`, `013`, `005`

**Trechos recuperados:**

1. **[002] Solicitacao de viagens** — score `0.590`

   > Toda viagem corporativa deverá ser solicitada com antecedência mínima de 7 dias corridos em relação à data prevista de partida. A solicitação deverá conter o motivo da viagem, destino, período previsto, estimativa de despesas e centro de custo responsável.

2. **[014] Viagens emergenciais** — score `0.537`

   > Em situações excepcionais que exijam deslocamento imediato, a antecedência mínima de 7 dias poderá ser dispensada. A viagem emergencial deverá ser justificada formalmente e aprovada pelo gestor imediato. As demais regras de prestação de contas e comprovação de despesas permanecem aplicáveis.

3. **[010] Prazo para prestacao de contas** — score `0.512`

   > O colaborador deverá apresentar a prestação de contas em até 5 dias úteis após o retorno da viagem. A prestação deverá conter os comprovantes das despesas e a descrição dos gastos realizados, organizados por categoria.

4. **[013] Devolucao de valores nao utilizados** — score `0.500`

   > Caso o valor adiantado seja superior às despesas efetivamente realizadas, o colaborador deverá devolver a diferença à empresa no prazo de 5 dias úteis após o retorno da viagem. A devolução deverá ser realizada por meio de transferência para a conta indicada pelo setor financeiro.

5. **[005] Hospedagem** — score `0.489`

   > A hospedagem deverá ser realizada preferencialmente em hotéis conveniados à empresa. O limite de reembolso para hospedagem é de R$ 350,00 por diária, incluindo taxas obrigatórias. Despesas superiores a esse limite deverão ser previamente autorizadas pela diretoria responsável.

**Resposta gerada:**

Não encontrei informações suficientes na documentação disponibilizada para responder a essa pergunta.

**Fontes usadas:** nenhuma

**Resposta de referência do desafio:**

A documentação disponibilizada não trata de férias; portanto, não é possível responder com base na política fornecida.

**Métricas:** Hit@K=não se aplica (fora da base); recusa correta=sim; citação válida=sim; latência=77859 ms.

### q11 — controle negativo

**Pergunta:** A empresa oferece auxílio para trabalho remoto?

**Chunks esperados:** nenhum (deve recusar)

**Chunks recuperados:** `007`, `005`, `012`, `010`, `014`

**Trechos recuperados:**

1. **[007] Transporte terrestre** — score `0.530`

   > A empresa permite o reembolso de despesas com táxi, aplicativos de transporte e transporte público durante viagens corporativas. O colaborador deverá priorizar alternativas economicamente mais vantajosas, considerando segurança e disponibilidade. O uso de veículo particular poderá ser reembolsado mediante autorização prévia do gestor imediato, com valor de R$ 1,20 por quilômetro rodado.

2. **[005] Hospedagem** — score `0.480`

   > A hospedagem deverá ser realizada preferencialmente em hotéis conveniados à empresa. O limite de reembolso para hospedagem é de R$ 350,00 por diária, incluindo taxas obrigatórias. Despesas superiores a esse limite deverão ser previamente autorizadas pela diretoria responsável.

3. **[012] Adiantamento de despesas** — score `0.458`

   > O colaborador poderá solicitar adiantamento financeiro para custear despesas previstas na viagem. A solicitação deverá ser realizada juntamente com o pedido de viagem e estará sujeita à aprovação do gestor imediato. O valor do adiantamento não poderá ultrapassar 70% da estimativa total das despesas autorizadas.

4. **[010] Prazo para prestacao de contas** — score `0.430`

   > O colaborador deverá apresentar a prestação de contas em até 5 dias úteis após o retorno da viagem. A prestação deverá conter os comprovantes das despesas e a descrição dos gastos realizados, organizados por categoria.

5. **[014] Viagens emergenciais** — score `0.426`

   > Em situações excepcionais que exijam deslocamento imediato, a antecedência mínima de 7 dias poderá ser dispensada. A viagem emergencial deverá ser justificada formalmente e aprovada pelo gestor imediato. As demais regras de prestação de contas e comprovação de despesas permanecem aplicáveis.

**Resposta gerada:**

Não encontrei informações suficientes na documentação disponibilizada para responder a essa pergunta.

**Fontes usadas:** nenhuma

**Resposta de referência do desafio:**

A documentação disponibilizada não trata de auxílio para trabalho remoto; portanto, não é possível responder com base na política fornecida.

**Métricas:** Hit@K=não se aplica (fora da base); recusa correta=sim; citação válida=sim; latência=75011 ms.

## Limitações conhecidas

- A base é fictícia, fixa e tem 15 chunks; não há busca web nem conhecimento externo.
- Os arquivos não informam versão, data de vigência ou área responsável pela política.
- Não há memória de conversa: cada pergunta é avaliada isoladamente.
- Respostas de um LLM local podem variar com versão do modelo e parâmetros de execução; a configuração avaliada está registrada no início deste relatório.
- A avaliação automática de citações verifica a origem dos IDs, não se cada afirmação é integralmente sustentada pelo trecho. A revisão qualitativa é necessária para essa dimensão.
