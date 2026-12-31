# Entrega Executiva — Assistente Corporativo

| Item | Informação |
|---|---|
| **Projeto** | Assistente Corporativo — Desafio 2 |
| **Origem** | Fast Track IA T1 — pasta `desafios/assistente-corporativo` |
| **Autor** | Marco Pereira |
| **Data da entrega** | 31 de dezembro de 2026 |
| **Repositório** | https://github.com/marcofpereira-ai/assistente-corporativo |
| **Versão** | `0.1.0` |
| **Licença** | MIT |

---

## 1. Resumo executivo

O projeto entrega um assistente virtual baseado em **RAG (Retrieval-Augmented Generation)** para responder dúvidas sobre uma política fictícia de **viagens corporativas e reembolsos**. A solução combina:

- base de 15 chunks fornecidos, sem re-segmentação;
- tratamento auditável dos dados;
- embeddings multilíngues `bge-m3`;
- índice vetorial FAISS;
- orquestração com **LangGraph**;
- geração com LLM local ou endpoint compatível com OpenAI;
- validação de fontes e fallback seguro;
- CLI e interface web em Streamlit;
- avaliação reproduzível com evidências.

O resultado principal é uma solução executável localmente, com 46 testes passando, 8/8 de recuperação dos chunks esperados, 3/3 de recusas corretas e 11/11 de citações válidas na avaliação final.

## 2. Problema e abordagem

A política define valores, prazos, autorizações e exceções que não podem ser inventados. O assistente não trata o LLM como fonte autônoma de regras: ele recupera trechos da documentação, monta um contexto, pede uma resposta estruturada e só a aceita quando há fonte válida entre os chunks recuperados.

Fluxo conceitual:

```text
chunks/*.txt
  → validação + tratamento
  → embeddings
  → FAISS

pergunta
  → embedding
  → busca semântica Top-K
  → LangGraph: retrieve → generate → validate
  → resposta com fontes ou fallback
```

O detalhamento arquitetural está em [arquitetura-e-decisoes.md](arquitetura-e-decisoes.md).

## 3. Componentes entregues

| Componente | Implementação | Evidência |
|---|---|---|
| Ingestão e tratamento | `src/assistente_corporativo/documents.py` | [Diagnóstico da base](diagnostico-base.md) e testes unitários |
| Embeddings | Ollama `bge-m3` ou endpoint OpenAI-compatible | `embeddings.py` e configuração em `.env.example` |
| Banco vetorial | FAISS `IndexFlatIP` + manifesto JSON | `vector_store.py` e `test_indexing.py` |
| Recuperação | Embedding da pergunta + Top-K configurável | `retrieval.py` |
| Orquestração | LangGraph com estado tipado, nós e transições condicionais | `graph.py` e `test_graph.py` |
| Geração | LLM com temperatura 0 e saída estruturada | `generation.py` e `prompts.py` |
| Validação | Fontes, ID, resposta vazia, insuficiência e fallback | `graph.py`, `test_graph.py` |
| CLI | `validate`, `index`, `ask` e `evaluate` | `cli.py` |
| Interface web | Streamlit com conversa, fontes, Top-K e painel de avaliação | `ui.py`, `app.py` e [screenshot](images/interface.png) |
| Avaliação | 11 casos, métricas e relatório Markdown/JSON | `evaluation.py`, `golden_set.json`, [evidências](testes-e-avaliacao.md) |
| CI | Lint e testes unitários no GitHub Actions | `.github/workflows/ci.yml` |

## 4. Tratamento e qualidade da base

A base original foi preservada em `chunks/`. A auditoria encontrou 15 arquivos íntegros em UTF-8, sem BOM, com IDs sequenciais, sem caracteres de controle, sem duplicatas e sem chunks vazios. O tratamento não foi uma reescrita de conteúdo: foi uma camada de validação, normalização de forma e enriquecimento de metadados.

### Por que a base precisa de tratamento

| Achado | Risco para o RAG | Tratamento aplicado |
|---|---|---|
| ID e título existem apenas no nome do arquivo | Citação ou recuperação sem origem confiável | Extração de `id`, `title` e `source` |
| Ausência de versão, vigência e área responsável | Resposta sem noção de validade documental | Dados não são inventados; limitação registrada e hash do conjunto mantido |
| Sobreposição temática entre chunks | Resposta parcial ou duplicidade de evidência | Detecção de similaridade sem remoção de conteúdo complementar |
| Valores, prazos e exceções em texto normativo | Normalização inadequada alteraria o significado | Normalização apenas de forma; texto original preservado |
| Base deliberadamente incompleta | Alucinação em assuntos ausentes | Prompt restritivo + fallback + casos negativos na avaliação |
| Ausência de metadados de governança e de contrato de qualidade | Falhas silenciosas de ingestão | Regras bloqueantes, fingerprint, manifesto e auditoria |

O diagnóstico completo, com métricas e justificativa, está em [diagnostico-base.md](diagnostico-base.md).

## 5. Atendimento aos requisitos do desafio

| Requisito | Atendimento | Evidência |
|---|---|---|
| **RF01 — Indexação** | Embeddings dos 15 chunks e persistência em FAISS com textos e metadados. | `indexing.py`, `vector_store.py` e `artifacts/index` gerado localmente |
| **RF02 — Busca semântica** | Busca por similaridade de cosseno com Top-K configurável. | `retrieval.py` e testes |
| **RF03 — LangGraph** | Grafo `retrieve → generate → validate`, com rota alternativa para `insufficient`. | `graph.py` |
| **RF04 — Reranking** | Fora do MVP; decisão registrada e ponto de extensão documentado. | [Arquitetura e decisões](arquitetura-e-decisoes.md) |
| **RF05 — Geração** | LLM configurável, temperatura 0 e contexto documental. | `generation.py` e `prompts.py` |
| **RF06 — Fundamentação** | Uso obrigatório de IDs recuperados, fontes exibidas e revisão qualitativa. | `graph.py`, [resultados](testes-e-avaliacao.md) |
| **RF07 — Ausência de contexto** | Fallback determinístico quando não há evidência, o modelo marca insuficiência ou falta fonte válida. | `graph.py`, casos 7, 10 e 11 da avaliação |
| **Entregáveis** | Código-fonte, `chunks/`, `pyproject.toml`, `uv.lock`, instruções, evidências e licença. | Repositório e [README](../README.md) |

As recomendações do desafio também foram atendidas: variáveis de ambiente, Top-K configurável, registro dos chunks recuperados, origem das informações, separação em módulos e prompt de restrição.

## 6. Avaliação

A avaliação utiliza as 9 perguntas do desafio e 2 controles negativos adicionais. A execução final está registrada em [testes-e-avaliacao.md](testes-e-avaliacao.md) e em `evaluation/results/latest.json`.

| Indicador | Resultado |
|---|---|
| Casos avaliados | 11 |
| Perguntas respondíveis | 8 |
| Chunks esperados recuperados (Hit@K) | **8/8 — 100%** |
| Recall médio dos chunks esperados | **100%** |
| Recusas corretas | **3/3 — 100%** |
| Citações válidas | **11/11 — 100%** |
| Erros de execução | 0 |
| Latência média por pergunta | aproximadamente 93 s em CPU local |
| Testes automatizados | **46 passando** — 44 unitários e 2 de integração |
| Validação em Python 3.11.6 | 44 testes unitários passando em ambiente separado |

### Revisão qualitativa

Sete respostas foram consideradas completas e quatro foram aprovadas com ressalva de completude (q03, q04, q05 e q09). Os núcleos das respostas e as fontes estavam corretos, mas algumas condições ou totais não foram explicitados no texto, embora estivessem disponíveis nos chunks recuperados. O registro completo e a nota de transparência sobre a revisão estão em `evaluation/qualitative_review.json` e no relatório de evidências.

## 7. Diferenciais da entrega

1. **Tratamento da base como premissa:** a auditoria vai além de verificar se o arquivo abre; valida integridade, origem, duplicidade, sobreposição e governança.
2. **Fundamentação verificável:** o modelo não devolve apenas texto; devolve IDs que precisam existir no conjunto recuperado.
3. **Streamlit com evidências:** o usuário conversa, vê fontes, consulta Top-K e verifica os resultados da avaliação.
4. **Provedor flexível:** Ollama local por padrão e endpoint compatível com OpenAI para geração e embeddings.
5. **Avaliação reproduzível:** a mesma base de perguntas pode ser executada novamente com outro modelo ou provedor.
6. **CI e testes:** a entrega não depende de validação exclusivamente manual.

O caminho `openai` foi exercitado contra o endpoint `/v1` do Ollama local, para geração e embeddings. Não houve chamada a um provedor externo real porque nenhuma chave de API externa foi fornecida neste ambiente.

## 8. Limitações e roadmap

| Fase | Escopo | Status |
|---|---|---|
| **Fase I** | RAG, LangGraph, FAISS, tratamento da base, CLI, Streamlit, avaliação e CI | ✅ Concluída |
| **Fase II** | Nó de verificação de fidelidade (groundedness) e regeneração/fallback | 📋 Recomendada |
| **Fase III** | Recuperação híbrida BM25 + vetorial com RRF e comparação com a linha de base | 📋 Recomendada |
| **Fase IV** | Feedback do usuário, ampliação da base de avaliação e mineração de erros | 📋 Planejada |
| **Fase V** | Deploy com autenticação, gestão de segredos e embeddings em nuvem | 📋 Visão futura |

Limitações atuais: base pequena e fictícia; ausência de memória de conversa; validação automática de citações não faz entailment completo; sem autenticação ou observabilidade de produção; execução externa em nuvem ainda depende de credenciais e modelo escolhidos pelo usuário.

## 9. Acesso rápido

| Artefato | Link |
|---|---|
| **Repositório GitHub** | https://github.com/marcofpereira-ai/assistente-corporativo |
| **README** | [README.md](../README.md) |
| **Arquitetura e decisões** | [arquitetura-e-decisoes.md](arquitetura-e-decisoes.md) |
| **Diagnóstico da base** | [diagnostico-base.md](diagnostico-base.md) |
| **Evidências de avaliação** | [testes-e-avaliacao.md](testes-e-avaliacao.md) |
| **Metadados do GitHub** | [GITHUB_ABOUT.md](GITHUB_ABOUT.md) |
| **Interface web** | `uv run streamlit run app.py` |
| **Testes** | `uv run pytest -q` |

## 10. Uso de IA e licença

O desenvolvimento foi conduzido com apoio de agente de IA, com requisitos e decisões registrados em `docs/`, execução local dos modelos, testes automatizados e revisão qualitativa registrada. Não foram usados dados pessoais reais.

Distribuído sob a licença **MIT**. Consulte [LICENSE](../LICENSE).

