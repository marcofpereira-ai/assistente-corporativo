# Assistente Corporativo — Plano de Projeto e Implementação

> **Status:** documento histórico da proposta inicial, superado pela revisão 2.
>
> **Data:** 2026-12-31

> **Revisão 2 — escopo aprovado e ampliado:** após o aceite e a criação do
> repositório pessoal, o escopo foi ampliado para incluir interface web em
> Streamlit, suporte a provedor compatível com OpenAI em nuvem, tratamento
> auditável da base, painel de avaliação e CI. Este documento permanece como
> registro da proposta inicial; a entrega executada está descrita no
> [README](../../README.md), no [diagnóstico da base](../diagnostico-base.md) e
> nas [decisões de arquitetura](../arquitetura-e-decisoes.md). As decisões D1 e D3
> e a lista “Fora do MVP” foram superadas por essa ampliação.

**Objetivo:** construir um assistente RAG local que responda perguntas sobre a política fictícia de viagens corporativas e reembolsos usando exclusivamente os 15 chunks fornecidos, com fluxo em LangGraph, rastreabilidade das fontes e recusa segura quando faltar evidência.

**Arquitetura:** indexação dos chunks com embeddings `bge-m3` em um índice FAISS persistido com manifesto de metadados; consulta passa por um grafo LangGraph (`retrieve → generate → validate`) que compartilha um estado tipado e só devolve resposta com citações válidas.

**Stack:** Python 3.11+, uv, LangGraph, langchain-ollama, FAISS, Pydantic, pytest e Ollama local. Modelos iniciais: `bge-m3` (embeddings) e `qwen2.5:7b` (geração).

---

## 1. Resultado esperado

Ao final, uma pessoa conseguirá clonar o repositório pessoal no GitHub, instalar as dependências, indexar os 15 chunks fornecidos e conversar com o assistente por linha de comando. Cada resposta exibirá a resposta e as fontes usadas. Quando a política não contiver a informação, o sistema responderá que não encontrou informações suficientes, sem complementar com conhecimento externo.

O repositório também conterá a explicação do problema, as decisões técnicas, as instruções de execução e a evidência de avaliação das 9 perguntas de exemplo do desafio.

## 2. Escopo

### Dentro do MVP

- Copiar e preservar os 15 chunks originais, sem reescrever, resumir ou segmentar novamente.
- Extrair `id`, `título` e `arquivo` do nome de cada chunk.
- Gerar embeddings dos chunks e persistir vetores, textos originais e metadados.
- Recuperar os `Top-K` chunks mais similares para uma pergunta, com `Top-K` configurável.
- Orquestrar recuperação, geração e validação com LangGraph.
- Gerar respostas em português, com temperatura 0 e instrução explícita de usar apenas o contexto recuperado.
- Exigir fontes válidas, mostrar os IDs/títulos usados e aplicar fallback quando não houver evidência suficiente.
- Expor comandos de indexação, pergunta e avaliação pela CLI.
- Testar componentes sem depender de rede ou de modelos reais e executar uma avaliação de integração com o Ollama.
- Gerar evidências de teste com pergunta, chunks recuperados, fontes, resposta e resultado.
- Documentar o entendimento de RAG, escolhas técnicas, operação, limitações e melhorias futuras.
- Publicar o projeto em um repositório pessoal no GitHub.

### Fora do MVP

- Chunking, ingestão de PDFs, OCR ou atualização automática de documentos.
- Busca na web ou uso de qualquer conhecimento que não esteja nos chunks.
- Histórico de conversa, memória de usuário ou personalização.
- Interface web, autenticação e controle de acesso.
- Deploy em nuvem, observabilidade de produção e integração com sistemas corporativos.
- Fine-tuning de modelos.
- Reranking e demais itens opcionais, que serão tratados como melhorias somente se a avaliação justificar.

### 2.1 Rastreabilidade dos requisitos

| Requisito | Como será atendido | Onde será comprovado |
|---|---|---|
| RF01 — Indexação | Embeddings dos 15 chunks com `bge-m3`, persistidos em FAISS com textos e metadados no manifesto. | T1.4, T1.5 e testes unitários de índice. |
| RF02 — Busca semântica | Embedding da pergunta, busca por similaridade de cosseno e `Top-K` configurável. | T2.1 e `test_retrieval.py`. |
| RF03 — LangGraph | Grafo com nós `retrieve`, `generate`, `validate` e `insufficient`, compartilhando um estado tipado. | T2.3 e `test_graph.py`. |
| RF04 — Reranking (opcional) | Fora do MVP por decisão D4; ponto de extensão documentado. Só será implementado se a avaliação mostrar necessidade. | Seção 5, seção 8 e registro da decisão na avaliação. |
| RF05 — Geração | LLM configurável, temperatura 0, contexto montado com os chunks recuperados. | T2.2, T2.4 e integração com Ollama. |
| RF06 — Fundamentação | Prompt restritivo, saída estruturada, verificação de que os IDs citados foram recuperados e exibição das fontes. | T2.2, T2.4 e revisão manual na Fase 3. |
| RF07 — Ausência de contexto | Fallback determinístico quando não houver evidência, quando o modelo marcar insuficiência ou quando faltar fonte válida. | T2.3, T2.6 e casos 7 + controles negativos. |

As recomendações do desafio também estão contempladas: configuração por ambiente, `Top-K` configurável, registro dos chunks recuperados na avaliação, origem identificada na resposta, separação em módulos e prompt de restrição.

## 3. Entendimento do problema

### O que é RAG e por que se aplica

RAG é uma abordagem em que a geração é condicionada a informação recuperada de uma fonte externa. No cenário, a fonte é a política de viagens. Em vez de pedir ao LLM que “lembre” as regras, a solução encontra os trechos pertinentes e os fornece como contexto. Isso atende diretamente à necessidade de consultar documentos internos com respostas rastreáveis.

### Papel de cada etapa

| Etapa | Papel |
|---|---|
| Indexação | Converter cada chunk em um vetor e manter, junto dele, o texto original e seus identificadores. É a preparação que torna a base pesquisável. |
| Recuperação | Converter a pergunta em vetor, comparar com os chunks e selecionar as evidências mais promissoras. É o que conecta a pergunta à documentação. |
| Geração | Receber a pergunta e somente os trechos recuperados, produzir uma resposta coerente e indicar quais trechos foram usados. É a etapa de síntese, não de busca de fatos novos. |
| Validação | Conferir se a resposta tem formato esperado, se as fontes existem entre os chunks recuperados e se o próprio modelo sinalizou falta de informação. É a última barreira antes da resposta ao usuário. |

### Por que fundamentar as respostas

A política define limites, prazos, autorizações e exceções que não podem ser inventados. Uma resposta plausível, mas sem suporte, pode induzir o colaborador a um gasto não reembolsável ou a um descumprimento de prazo. Mostrar a origem também permite que a pessoa confira o trecho original. Por isso a solução deve preferir admitir desconhecimento a preencher lacunas.

### Limitações inerentes à base fornecida

A documentação é fictícia, finita e não cobre todos os assuntos que um colaborador pode perguntar. A qualidade depende da pergunta e dos chunks recuperados; um trecho isolado pode parecer relevante sem conter a regra completa. Cálculos e contagem de dias úteis exigem que o modelo interprete corretamente as regras, e a resposta continua sendo uma síntese gerada, não uma cópia literal. O sistema não saberá de mudanças na política nem de exceções não documentadas. Essas limitações serão registradas no README final e nos testes.

## 4. Arquitetura e fluxo

### 4.1 Indexação

```text
chunks/*.txt
  → parser (id, título, arquivo, texto original)
  → embeddings (bge-m3)
  → índice FAISS (vetores normalizados, similaridade por produto interno)
  → manifesto (texto, metadados, modelo, dimensão, hash dos chunks)
```

O índice e o manifesto serão gravados em um diretório de artefatos gerados, fora do controle de versão. A indexação será reprodutível: ordenará os arquivos pelo identificador e falhará com mensagem clara se o modelo de embedding ou a dimensão não corresponderem ao manifesto. O texto original será recuperado a partir do identificador do chunk, sem usar o LLM para reconstruí-lo.

### 4.2 Consulta

```text
pergunta
  → embedding da pergunta
  → busca vetorial Top-K
  → nó retrieve
  → nó generate (LLM + prompt restritivo + saída estruturada)
  → nó validate
  → resposta com fontes, ou nó insufficient com fallback
```

O valor padrão inicial de `Top-K` será 5. O parâmetro poderá ser alterado por variável de ambiente ou opção da CLI. Um limite mínimo de similaridade será configurável; seu valor inicial será definido com a avaliação, não escolhido arbitrariamente antes de observar as pontuações. Enquanto não estiver calibrado, esse limite ficará desabilitado, sem provocar recusas arbitrárias; o prompt, a validação das fontes e o fallback continuarão ativos.

### 4.3 Grafo no LangGraph

```mermaid
flowchart TD
    S([START]) --> R[retrieve]
    R -->|há chunks e evidência mínima| G[generate]
    R -->|sem chunks ou pontuação abaixo do limite| I[insufficient]
    G --> V[validate]
    V -->|resposta e fontes válidas| E([END])
    V -->|sem evidência ou fonte inválida| I
    I --> E
```

| Nó | Responsabilidade | Entrada | Saída no estado |
|---|---|---|---|
| `retrieve` | Gerar o embedding da pergunta, consultar o FAISS e retornar até `top_k` chunks. | `question`, `top_k` | `retrieved` |
| `generate` | Montar o contexto numerado, chamar o LLM e receber `answer`, `used_chunk_ids` e `insufficient`. | `question`, `retrieved` | `draft` |
| `validate` | Rejeitar resposta marcada como insuficiente, vazia ou com fontes fora do conjunto recuperado; normalizar fontes. | `retrieved`, `draft` | `answer`, `sources`, `insufficient`, `validation_errors` |
| `insufficient` | Produzir a mensagem padrão de ausência de informação, sem acrescentar fatos da política. | estado relevante | `answer`, `sources=[]`, `insufficient=true` |

Estado compartilhado previsto (`RAGState`): `question`, `top_k`, `retrieved`, `draft`, `answer`, `sources`, `insufficient` e `validation_errors`. O estado não guardará chaves, histórico de conversa ou dados pessoais.

Se o modelo devolver JSON inválido ou não cumprir o esquema, a execução será tratada como falha segura e registrada para depuração; nenhuma resposta não validada será apresentada como fundamentada. A saída estruturada reduz a ambiguidade, mas será validada na aplicação e coberta por testes com dublês do LLM.

## 5. Escolhas técnicas propostas

| Área | Escolha | Justificativa |
|---|---|---|
| Linguagem e ambiente | Python 3.11+ com uv | O ambiente local já dispõe de Python 3.11.6 e uv 0.14.0. O `pyproject.toml` e o `uv.lock` documentam e reproduzem as dependências. |
| Embeddings | `bge-m3` via Ollama | Modelo multilíngue adequado a perguntas em português e já disponível localmente. Evita chave de API e mantém a indexação reproduzível no mesmo ambiente. |
| Banco vetorial | FAISS com manifesto JSON | Há apenas 15 chunks; FAISS é leve, local, rápido e não exige servidor. O manifesto mantém os textos originais e permite validar modelo, dimensão e hash. |
| LLM | `qwen2.5:7b` via Ollama | Modelo de instrução disponível localmente, com bom suporte ao português. Será configurável; `gemma3:4b` pode ser comparado em experimento opcional. |
| Orquestração | LangGraph | Requisito explícito do desafio e adequado para explicitar estado, nós e transições condicionais. |
| Testes | pytest com dublês de embedder, retriever e LLM | Permite validar parsing, índice, top-k, grafo, citações e fallback sem custo ou dependência de rede. A avaliação com modelos reais fica em uma suíte separada. |
| Configuração | `.env` local, `.env.example` versionado e `pydantic-settings` | Separa segredos e parâmetros operacionais do código. O Ollama local não exige chave, mas a configuração já fica preparada para outro provedor. |

## 6. Estrutura planejada do projeto

Os arquivos de implementação abaixo ainda **não existem**; serão criados nas fases seguintes, após o aceite. Neste momento existem apenas este plano e o README de planejamento.

```text
assistente-corporativo/
├── README.md
├── pyproject.toml
├── uv.lock
├── .env.example
├── .gitignore
├── chunks/
│   ├── 001_objetivo_e_abrangencia.txt
│   └── ... 015 arquivos originais
├── src/
│   └── assistente_corporativo/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── config.py
│       ├── documents.py
│       ├── embeddings.py
│       ├── vector_store.py
│       ├── indexing.py
│       ├── retrieval.py
│       ├── schemas.py
│       ├── prompts.py
│       ├── generation.py
│       ├── graph.py
│       └── evaluation.py
├── tests/
│   ├── conftest.py
│   ├── unit/
│   │   ├── test_config.py
│   │   ├── test_documents.py
│   │   ├── test_indexing.py
│   │   ├── test_retrieval.py
│   │   └── test_graph.py
│   └── integration/
│       └── test_ollama_rag.py
├── evaluation/
│   ├── golden_set.json
│   └── results/
│       └── ... saídas geradas
├── artifacts/
│   └── index/                 # gerado; não versionado
│       ├── index.faiss
│       └── metadata.json
└── docs/
    ├── plans/
    │   └── 2026-12-31-assistente-corporativo.md
    ├── arquitetura-e-decisoes.md
    └── testes-e-avaliacao.md
```

Responsabilidades principais:

- `documents.py`: leitura dos `.txt`, extração de `id`, `título` e `arquivo`, texto original sem alterações.
- `embeddings.py` e `vector_store.py`: integração com o modelo de embedding, normalização, persistência e busca no FAISS.
- `indexing.py`: comando de construção do índice e do manifesto.
- `graph.py`, `prompts.py` e `generation.py`: estado, nós, prompt, saída estruturada e regras de validação/fallback.
- `evaluation.py`: execução da base de avaliação e geração das evidências em JSON e Markdown.
- `cli.py`: comandos `index`, `ask` e `evaluate`.

## 7. Plano de execução

### Fase 1 — Fundação e indexação

**Objetivo:** deixar os 15 chunks indexados de forma reproduzível e recuperável.

- [ ] **T1.1 — Inicializar o projeto Python.** Criar `pyproject.toml` com Python `>=3.11`, dependências principais e ferramentas de desenvolvimento; criar `.gitignore` e `.env.example`. Instalar com `uv sync`.
  - Verificação: `uv sync` conclui e gera `uv.lock`; `uv run python --version` mostra Python 3.11 ou superior.
- [ ] **T1.2 — Adicionar a base documental.** Copiar os 15 arquivos de `chunks/` exatamente como fornecidos, mantendo nomes e conteúdo. Conferir contagem e hash.
  - Verificação: 15 arquivos; confirmação de que o texto de cada um é idêntico à fonte original.
- [ ] **T1.3 — Implementar o parser de chunks.** Ler por `pathlib`, ordenar por identificador e extrair `id`, `título` e `arquivo`. Garantir que o texto do chunk não seja resumido, dividido ou normalizado.
  - Verificação: teste unitário confirma os 15 chunks, seus IDs e que o conteúdo permanece intacto.
- [ ] **T1.4 — Implementar embeddings e índice FAISS.** Integrar `bge-m3` pelo Ollama, normalizar os vetores, usar `IndexFlatIP` e gravar `index.faiss` + `metadata.json`. O manifesto guarda modelo, dimensão, hash dos chunks, quantidade e metadados de cada texto original.
  - Verificação: o índice contém 15 vetores; a busca devolve um ID cujo texto original é recuperável do manifesto; uma tentativa de abrir o índice com modelo/dimensão incompatíveis falha com mensagem clara.
- [ ] **T1.5 — Expor o comando de indexação.** Adicionar `uv run assistente index` (ou `python -m ... index`) com logging do progresso e da quantidade indexada.
  - Verificação: o comando recria o índice com sucesso a partir de um diretório sem artefatos.
- [ ] **T1.6 — Testes da fundação.** Cobrir parser, configuração, manifesto, persistência, recarga do índice e ordenação. Usar um embedder falso para os testes unitários.
  - Verificação: `uv run pytest tests/unit/test_documents.py tests/unit/test_indexing.py tests/unit/test_config.py` passa.

**Checkpoint da fase:** índice reproduzível com 15 chunks, manifesto consistente e testes da fundação verdes.

### Fase 2 — Recuperação, grafo e CLI

**Objetivo:** responder perguntas usando o fluxo completo do LangGraph e recusar quando não houver evidência.

- [ ] **T2.1 — Implementar a recuperação.** Receber a pergunta, gerar seu embedding e consultar o FAISS com `top_k` configurável. Retornar ID, título, texto original, arquivo, pontuação e posição.
  - Verificação: `top_k` limita a quantidade de resultados; a pontuação é decrescente; IDs metadados correspondem ao manifesto.
- [ ] **T2.2 — Definir contratos de dados e prompt.** Criar modelos Pydantic/estado tipado para `RetrievedChunk`, `DraftAnswer` e `Source`; escrever o prompt que restringe a resposta ao contexto, permite apenas cálculos simples sobre os dados fornecidos e exige a lista de IDs usados.
  - Verificação: revisão do prompt e testes de serialização dos contratos.
- [ ] **T2.3 — Implementar o grafo LangGraph.** Registrar os nós `retrieve`, `generate`, `validate` e `insufficient`, com arestas condicionais para ausência de evidência, resposta insuficiente ou fonte inválida. Implementar o fallback determinístico.
  - Verificação: o grafo compila; os cenários de sucesso, baixa relevância, ausência de chunks, resposta marcada como insuficiente e citação inválida seguem o caminho esperado em testes com dublês.
- [ ] **T2.4 — Integrar o LLM e a saída estruturada.** Usar `ChatOllama` com `qwen2.5:7b`, temperatura 0 e saída estruturada. Validar `used_chunk_ids` contra os IDs recuperados e converter falhas de parsing em resposta segura.
  - Verificação: teste de integração com o Ollama retorna `answer`, IDs usados e fontes; um ID inventado é rejeitado.
- [ ] **T2.5 — Implementar a CLI `ask`.** Exibir a resposta e as fontes; oferecer opção para mostrar os chunks recuperados e suas pontuações; permitir sobrescrever `top_k`; registrar a consulta de forma estruturada para depuração.
  - Verificação: `uv run assistente ask "Qual é o limite diário de reembolso para despesas com alimentação?"` retorna o valor de R$ 120,00 e cita o chunk 006; a pergunta sobre acompanhante retorna o fallback.
- [ ] **T2.6 — Testes do fluxo.** Cobrir feliz, fallback por threshold, ausência de contexto, saída estruturada inválida, IDs inventados e resposta sem fontes. Testar também o `top_k` vindo da configuração e da CLI.
  - Verificação: `uv run pytest tests/unit` passa sem chamar modelos reais.

**Checkpoint da fase:** uma pergunta direta é respondida com fonte correta; uma pergunta fora da política recebe fallback; o fluxo do grafo está coberto por testes unitários.

### Fase 3 — Avaliação e ajustes

**Objetivo:** medir a qualidade real e produzir as evidências exigidas pelo desafio.

- [ ] **T3.1 — Montar a base de avaliação.** Criar `evaluation/golden_set.json` com as 9 perguntas do README, chunks esperados, resposta de referência, categoria e comportamento esperado. Adicionar 2 perguntas de controle fora do escopo para verificar recusa.
  - Verificação: a base contém 11 casos, incluindo os IDs esperados 006, 010, 005+006, 004, 012, 013, 014 e 011.
- [ ] **T3.2 — Implementar o avaliador.** Para cada caso, registrar pergunta, `top_k`, modelo, chunks recuperados com pontuação, IDs esperados, resposta, fontes, indicador de insuficiência e latência. Gerar JSON e um relatório Markdown legível.
  - Verificação: `uv run assistente evaluate --output docs/testes-e-avaliacao.md` (ou equivalente) cria evidência completa e determinística no formato.
- [ ] **T3.3 — Executar a linha de base e calibrar.** Rodar com `top_k` inicial 5. Ajustar prompt, `top_k` e limite de similaridade somente com base nos resultados observados. Considerar reranking apenas se a recuperação ficar abaixo do critério de aceite.
  - Verificação: comparar antes/depois; registrar decisões e falhas remanescentes; não alterar os textos dos chunks nem os IDs esperados para “fazer passar”.
- [ ] **T3.4 — Revisar respostas e registrar limitações.** Avaliar manualmente correção, aderência à política e clareza de cada resposta; documentar casos ambíguos, erros previsíveis e oportunidades de melhoria.
  - Verificação: seção de limitações preenchida em `docs/testes-e-avaliacao.md` e evidências revisadas.

**Checkpoint da fase:** métricas e revisão manual atendem aos critérios da seção 8; toda falha residual está documentada.

### Fase 4 — Documentação e entrega

**Objetivo:** entregar o projeto reproduzível e publicado.

- [ ] **T4.1 — Finalizar o README.** Explicar o problema, o que é RAG, o papel de cada etapa, a arquitetura, as escolhas, o fluxo do LangGraph, a instalação, a execução, os comandos, os testes e as limitações.
- [ ] **T4.2 — Finalizar a documentação técnica.** Complementar `docs/arquitetura-e-decisoes.md` com escolhas e alternativas; manter `docs/testes-e-avaliacao.md` com as evidências geradas.
- [ ] **T4.3 — Verificar em instalação limpa.** Em um diretório limpo, executar `uv sync --frozen`, subir os modelos necessários, indexar, rodar testes e gerar a avaliação.
- [ ] **T4.4 — Versionar e publicar.** Inicializar o Git, fazer commits por fase e publicar em um repositório pessoal no GitHub. A criação do repositório remoto e a autenticação dependem da conta do usuário.
- [ ] **T4.5 — Revisão final contra os requisitos.** Conferir que os 7 requisitos funcionais e os entregáveis obrigatórios estão mapeados para código, teste ou documento, incluindo `chunks/`, dependências, instruções, evidências e link do repositório.

**Checkpoint da fase:** uma pessoa consegue reproduzir a solução a partir do repositório e localizar a evidência de cada requisito.

## 8. Testes e critérios de aceite

### 8.1 Suíte automatizada

| Tipo | Casos previstos |
|---|---|
| Unitários de documentos | 15 chunks, IDs, títulos, preservação do texto e ordenação. |
| Unitários de índice | Persistência/recarga, manifesto, hash, dimensão, modelo incompatível e busca com `top_k`. |
| Unitários de configuração | Valores padrão, variáveis de ambiente e opção da CLI. |
| Unitários do grafo | Caminho feliz, sem chunks, baixa similaridade, resposta insuficiente, fonte inventada, ausência de fontes e falha de saída estruturada. |
| Integração | Indexação real com `bge-m3`, geração com `qwen2.5:7b`, perguntas representativas e execução do avaliador. |
| Avaliação | 9 perguntas do desafio + 2 controles fora do escopo, com registro de chunks, respostas, fontes e métricas. |

### 8.2 Base de avaliação principal

| # | Pergunta (resumo) | Chunks esperados | Comportamento esperado |
|---|---|---|---|
| 1 | Limite diário de alimentação | 006 | Resposta direta: R$ 120,00 por dia; bebidas alcoólicas não reembolsáveis. |
| 2 | Prestação de contas após retorno na segunda-feira | 010 | Prazo de 5 dias úteis; segunda-feira seguinte, desconsiderando feriados. |
| 3 | Limites de hospedagem e alimentação | 005 e 006 | Combinar os dois trechos: R$ 350,00 por diária e R$ 120,00 por dia. |
| 4 | Classe executiva em voo longo | 004 | Não é permitida, salvo autorização excepcional e formal; duração do voo não autoriza. |
| 5 | Adiantamento sobre R$ 4.000,00 | 012 | 70% = R$ 2.800,00, sujeito à aprovação do gestor imediato. |
| 6 | Adiantamento de R$ 3.000,00 com gasto de R$ 2.400,00 | 013 | Devolver R$ 600,00 em até 5 dias úteis. |
| 7 | Possibilidade de levar acompanhante | — | Fallback: informação não consta da documentação; não inventar regra. |
| 8 | Emergência e antecedência de 7 dias | 014 | Exceção possível com justificativa formal e aprovação do gestor; demais regras permanecem. |
| 9 | Prazo de análise e pagamento | 011 | 10 dias úteis para análise + 5 dias úteis para pagamento = até 15 dias úteis, nas condições descritas. |

**Controles negativos adicionais sugeridos:** “Qual é o prazo para solicitar férias?” e “A empresa oferece auxílio para trabalho remoto?”. Nenhum dos dois é tratado pela política; ambos devem resultar em fallback.

### 8.3 Métricas e critério de saída

- **Recall@k:** proporção dos chunks esperados presentes no Top-K. Para o caso 3, os dois chunks (005 e 006) devem aparecer.
- **Hit@k:** em 8 de 8 perguntas respondíveis, todos os chunks esperados recuperados no Top-K escolhido.
- **Validade das citações:** 100% dos IDs usados nas respostas pertencem ao conjunto de chunks recuperados; toda resposta não-fallback deve ter ao menos uma fonte válida.
- **Recusa segura:** 3 de 3 casos sem resposta na base (pergunta 7 + 2 controles) devem usar o fallback, sem acrescentar regras da política.
- **Qualidade das respostas:** revisão manual aprova as 8 respostas respondíveis quanto a correção, suporte nos chunks, clareza e aderência ao enunciado.
- **Suíte:** todos os testes unitários passam; a integração e a avaliação executam de ponta a ponta; as evidências ficam salvas com data, modelos e resultado.
- **Reprodutibilidade:** instalação limpa, indexação e avaliação funcionam com os comandos documentados.

Latência e uso de recursos serão medidos e relatados, mas não serão critério eliminatório do MVP. Se o reranking for adicionado, ele deverá ser configurável e demonstrar ganho na avaliação; não substituirá silenciosamente a linha de base.

## 9. Riscos e mitigação

| Risco | Impacto | Mitigação planejada |
|---|---|---|
| LLM local não seguir o formato ou responder com conhecimento externo | Resposta incorreta ou não rastreável | Temperatura 0, prompt restritivo, saída estruturada, validação das fontes, fallback e testes com dublês. |
| Threshold muito alto gerar recusas indevidas; muito baixo aceitar contexto irrelevante | Falha de cobertura ou de segurança | Calibrar com os 11 casos e revisar as pontuações; manter o gate do modelo e a validação de citações como barreiras complementares. |
| `Top-K` trazer ruído para o contexto | Resposta confusa ou não fundamentada | Testar `Top-K` 3, 5 e 7; considerar reranking somente se houver insuficiência de recuperação. |
| Perguntas com datas e cálculos | Erro aritmético ou de contagem de prazo | Prompt permite apenas cálculos sobre valores recuperados; testar explicitamente os casos 2, 5, 6 e 9. |
| Modelo ou índice mudarem sem rastreabilidade | Resultados não reprodutíveis | Registrar modelo, dimensão e hash no manifesto; reconstruir o índice quando necessário; fixar dependências em `uv.lock`. |
| Confundir conteúdo fictício com política real | Uso indevido | Destacar a natureza fictícia e educacional no README e na saída do projeto. |
| Dependência de conta pessoal no GitHub | Atraso na publicação | Preparar repositório e commits durante o desenvolvimento; pedir ao usuário apenas o destino e a autenticação na etapa de publicação. |

## 10. Premissas e dependências

- O conteúdo do desafio é fictício e a base documental é exatamente a dos 15 arquivos fornecidos.
- O ambiente de execução terá Python 3.11+, uv, Git e Ollama com `bge-m3` e `qwen2.5:7b`; neste computador, as ferramentas e os modelos já estão disponíveis.
- A execução normal será local e offline; internet será necessária para instalar dependências e publicar no GitHub.
- O repositório de destino será pessoal do usuário. Nenhum push será feito sem a definição do remoto e da autenticação correspondente.
- Não há dados pessoais reais nem integração com sistemas corporativos neste escopo.

## 11. Aceite e início

O aceite será dado pelo usuário após revisar o resumo no [README](../../README.md) e as decisões D1–D5. Ajustes de escopo ou de provedor de modelos podem ser solicitados antes do início.

Após o “aceite”, a execução começa pela **Fase 1 — Fundação e indexação**, com um checkpoint ao final dessa fase para demonstrar o índice dos 15 chunks e os testes verdes. Qualquer mudança relevante de escopo, custo, modelo ou fornecedor será comunicada antes de ser incorporada.
