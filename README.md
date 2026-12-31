# Assistente Corporativo — RAG com LangGraph

[![CI](https://github.com/marcofpereira-ai/assistente-corporativo/actions/workflows/ci.yml/badge.svg)](https://github.com/marcofpereira-ai/assistente-corporativo/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/Orquestra%C3%A7%C3%A3o-LangGraph-1C3C3C)](https://langchain-ai.github.io/langgraph/)
[![FAISS](https://img.shields.io/badge/Busca%20vetorial-FAISS-2563EB)](https://github.com/facebookresearch/faiss)
[![Ollama](https://img.shields.io/badge/LLM-Ollama%20local-111827)](https://ollama.com/)
[![OpenAI-compatible](https://img.shields.io/badge/LLM-OpenAI--compatible-10A37F)](https://platform.openai.com/docs/api-reference)
[![Streamlit](https://img.shields.io/badge/Interface-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **Assistente RAG com LangGraph** para consulta à política interna fictícia de viagens corporativas e reembolsos. Respostas baseadas exclusivamente nos 15 chunks fornecidos, com fontes verificáveis, recusa segura, tratamento de dados, CLI e interface web.
>
> **Projeto:** Desafio 2 — Assistente Corporativo · Fast Track IA T1  
> **Repositório:** [marcofpereira-ai/assistente-corporativo](https://github.com/marcofpereira-ai/assistente-corporativo)  
> **Licença:** [MIT](LICENSE)

> **Aviso:** a empresa e a política são fictícias. O conteúdo tem finalidade exclusivamente educacional.

## 📌 Status da entrega

| Item | Resultado |
|---|---|
| Implementação | ✅ RAG, LangGraph, FAISS, CLI, Streamlit e provedor OpenAI-compatible |
| Testes automatizados | ✅ 46 passando — 44 unitários + 2 de integração |
| CI | ✅ GitHub Actions |
| Avaliação automática | ✅ 8/8 recuperação · 3/3 recusas · 11/11 citações válidas |
| Revisão qualitativa | ℹ️ 7 respostas completas · 4 com ressalva de completude |
| Base documental | ✅ 15/15 arquivos válidos · 0 duplicatas · 2 alertas registrados |
| Nuvem externa | ⚠️ Integração validada contra endpoint local compatível; sem chave externa configurada |

As evidências estão em [docs/testes-e-avaliacao.md](docs/testes-e-avaliacao.md) e o diagnóstico da base em [docs/diagnostico-base.md](docs/diagnostico-base.md).

![Interface web do assistente](docs/images/interface.png)

## ✨ Destaques

- **RAG completo:** indexação, busca semântica, recuperação Top-K, geração e validação.
- **LangGraph:** fluxo explícito `retrieve → generate → validate`, com estado compartilhado e fallback seguro.
- **Respostas fundamentadas:** o LLM precisa devolver os IDs dos trechos usados; a aplicação valida essas fontes antes de responder.
- **Tratamento da base:** validação de UTF-8 e estrutura, normalização não destrutiva, metadados explícitos, detecção de duplicatas e relatório de qualidade.
- **Duas interfaces:** CLI e interface web em Streamlit.
- **Dois provedores:** Ollama local por padrão e endpoint compatível com a API OpenAI em nuvem, configurável por ambiente.
- **Avaliação reproduzível:** 9 perguntas do desafio + 2 controles negativos, com evidências de chunks, respostas, fontes e métricas.
- **CI:** lint e testes unitários no GitHub Actions.

## 🎯 Resumo do desafio

O desafio fornece 15 trechos já segmentados de uma política interna. Não é necessário fazer novo chunking e o conteúdo deve ser utilizado como fornecido. A solução precisa:

1. gerar embeddings dos chunks e armazená-los em um banco vetorial;
2. recuperar os trechos mais relevantes para uma pergunta, com Top-K configurável;
3. usar LangGraph para organizar recuperação e geração;
4. gerar respostas com um LLM usando apenas o contexto recuperado;
5. informar quando a documentação não contiver a resposta;
6. registrar a origem das informações e apresentar evidências de teste;
7. disponibilizar o código em um repositório pessoal no GitHub.

Todos esses pontos estão implementados. Este README explica o entendimento do problema, arquitetura, escolhas, execução e limitações; o detalhamento técnico está em [docs/arquitetura-e-decisoes.md](docs/arquitetura-e-decisoes.md).

## 🧠 Entendimento do problema

**O que é RAG e por que se aplica?** RAG combina recuperação de informação com geração por LLM. A pergunta é transformada em vetor, os chunks mais similares são recuperados de uma base externa e esses trechos são enviados ao modelo como contexto. Assim, o LLM sintetiza informação documentada em vez de depender de sua memória.

**Papel de cada etapa:**

| Etapa | Papel no projeto |
|---|---|
| Indexação | Preparar os 15 chunks, gerar embeddings e persistir vetores com textos e metadados. |
| Recuperação | Encontrar os trechos mais próximos da pergunta, usando similaridade de cosseno no FAISS. |
| Geração | Produzir uma resposta em português a partir do contexto recuperado. |
| Validação | Verificar se a resposta tem fontes válidas, não foi marcada como insuficiente e não está vazia. |

**Por que fundamentar as respostas?** Porque a política contém valores, prazos, autorizações e exceções que não podem ser inventados. Uma resposta sem suporte pode induzir a um gasto não reembolsável ou a um atraso na prestação de contas. Exibir a fonte permite ao usuário conferir o trecho original.

**Limitações da base:** ela é fictícia, fixa, tem apenas 15 chunks e não trata de todos os assuntos possíveis. Perguntas ambíguas, cálculos, datas e termos subjetivos dependem da interpretação do modelo. A ausência de resposta deve ser respondida com o fallback, nunca com conhecimento externo. O sistema não tem memória de conversa no MVP.

## 🏗️ Arquitetura

```mermaid
flowchart LR
    subgraph Ingestao["Ingestão e tratamento"]
        A["chunks/*.txt"] --> B["Validação + metadados + normalização para busca"]
        B --> C["Embeddings"]
        C --> D[("FAISS + metadata.json")]
    end

    subgraph Consulta["Consulta"]
        Q["Pergunta"] --> R["Embedding da pergunta"]
        R --> S["Busca semântica Top-K"]
        D --> S
        S --> T["LangGraph: retrieve → generate → validate"]
        T --> U["Resposta + fontes"]
        T --> V["Fallback seguro"]
    end

    U --> CLI["CLI"]
    U --> WEB["Interface web Streamlit"]
    T --> E["Avaliação e evidências"]
```

### Fluxo LangGraph

```mermaid
flowchart TD
    S([START]) --> R[retrieve]
    R -->|há chunks e evidência mínima| G[generate]
    R -->|sem chunks ou abaixo do limite| I[insufficient]
    G --> V[validate]
    V -->|resposta com fontes válidas| E([END])
    V -->|sem evidência ou fonte inválida| I
    I --> E
```

| Nó | Responsabilidade |
|---|---|
| `retrieve` | Gera o embedding da pergunta, consulta o FAISS e retorna até `top_k` chunks com pontuação. |
| `generate` | Monta o contexto, chama o LLM e recebe `answer`, `used_chunk_ids` e `insufficient`. |
| `validate` | Rejeita resposta vazia, insuficiente, sem fontes ou com IDs que não estão entre os chunks recuperados. |
| `insufficient` | Devolve a mensagem padrão de ausência de informação, sem fontes e sem acrescentar regras. |

O estado compartilhado (`RAGState`) contém `question`, `top_k`, `retrieved`, `draft`, `answer`, `sources`, `insufficient` e `validation_errors`. A implementação está em [graph.py](src/assistente_corporativo/graph.py).

O limite mínimo de similaridade (`MIN_SIMILARITY`) é opcional e começa desabilitado. Mesmo sem ele, a resposta só é aceita com fonte válida. O Top-K padrão é 5 e pode ser alterado por ambiente, CLI ou interface web.

## 🧹 Tratamento da base documental

A base foi auditada antes da indexação. O relatório completo está em [docs/diagnostico-base.md](docs/diagnostico-base.md). Resultado resumido:

| Verificação | Resultado |
|---|---|
| Arquivos / identificadores | 15 arquivos; IDs `001`–`015` únicos e sequenciais |
| UTF-8 / BOM / caracteres invisíveis | 15/15 UTF-8 válidos; 0 BOM; 0 caracteres invisíveis |
| Fim de linha / whitespace | 15/15 LF; 0 tabs; 0 espaços duplicados |
| Tamanho | 4.494 bytes; 4.319 caracteres de conteúdo; 632 palavras |
| Duplicatas exatas | 0 |
| Dados pessoais / URLs / injection | Nenhum padrão encontrado nas verificações heurísticas |
| Alertas | metadados de governança ausentes; sobreposição temática entre regras complementares |

**Por que tratar se os arquivos parecem limpos?** Porque a qualidade do RAG depende de forma e estrutura, não apenas de não haver “sujeira” aparente. Os arquivos não contêm `id`/título no corpo, não têm versão ou data de vigência e possuem regras que se complementam entre chunks. O pipeline:

- exige UTF-8 válido, nome no padrão `NNN_titulo.txt`, IDs únicos e sequência sem lacunas;
- rejeita chunks vazios, caracteres de controle e duplicatas exatas;
- preserva o texto original em `Chunk.text`;
- cria `Chunk.search_text` com normalização NFC e de espaços apenas para busca/embedding;
- extrai ID, título e arquivo de origem;
- registra SHA-256 de cada arquivo e um fingerprint do conjunto;
- sinaliza ausência de governança e sobreposição temática sem remover regras;
- bloqueia o índice se a base, o modelo ou o endpoint de embeddings não corresponderem ao manifesto.

O texto original permanece imutável em `chunks/` e no manifesto. A normalização não reescreve conteúdo semântico. A camada está em [documents.py](src/assistente_corporativo/documents.py) e é coberta por testes.

## 🛠️ Escolhas técnicas

| Área | Escolha | Justificativa |
|---|---|---|
| Linguagem | Python 3.11+ e uv | Ambiente atual e `uv.lock` para reprodutibilidade. |
| Orquestração | LangGraph | Requisito do desafio e adequado para estado, nós e transições condicionais. |
| Embeddings | `bge-m3` via Ollama | Multilíngue, funciona localmente e atende ao português. |
| Banco vetorial | FAISS `IndexFlatIP` | Leve, offline e suficiente para 15 chunks; o manifesto mantém textos e metadados. |
| LLM padrão | `qwen2.5:7b` via Ollama | Modelo local disponível no ambiente, com instrução em português. |
| LLM em nuvem | Endpoint compatível com OpenAI | Permite trocar de provedor/modelo por ambiente, sem alterar o grafo. |
| Interface | Streamlit | Entrega web utilizável rapidamente e permite exibir fontes e painel de avaliação. |
| Reranking | Fora do MVP | Só se justifica com evidência de ganho; a linha de base já atende aos casos do desafio. |

Mais alternativas e trade-offs estão em [docs/arquitetura-e-decisoes.md](docs/arquitetura-e-decisoes.md).

## 🖥️ Interface web

```bash
uv run streamlit run app.py
```

Abra a URL exibida no terminal. A interface oferece:

- conversa com o assistente e histórico da sessão;
- controle de Top-K;
- exemplos de perguntas, incluindo um caso fora da base;
- **Fontes usadas** expansíveis, com o texto original do trecho;
- opção de exibir todos os chunks recuperados e suas pontuações;
- painel **Avaliação** com Hit@K, recall, recusas, citações, latência e detalhes por pergunta;
- aviso e botão de reindexação quando o índice não existe ou está desatualizado.

Se o índice ainda não existir, a própria interface permite criá-lo. O histórico não é persistido entre sessões e cada pergunta é avaliada isoladamente.

## ☁️ Provedores: local e nuvem

As configurações estão em [.env.example](.env.example). Copie para `.env` e ajuste:

```powershell
Copy-Item .env.example .env
```

### Ollama local (padrão)

```env
EMBEDDING_PROVIDER=ollama
EMBEDDING_MODEL=bge-m3
EMBEDDING_BASE_URL=http://localhost:11434

LLM_PROVIDER=ollama
LLM_MODEL=qwen2.5:7b
LLM_BASE_URL=http://localhost:11434
```

### LLM em nuvem

Use um identificador de modelo disponível na sua conta. O exemplo abaixo usa a URL oficial da OpenAI; para outro provedor compatível, altere `LLM_BASE_URL`.

```env
LLM_PROVIDER=openai
LLM_MODEL=MODEL_ID_DISPONIVEL_NA_SUA_CONTA
LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=SUA_CHAVE
LLM_STRUCTURED_MODE=json_schema
```

Se o provedor compatível não aceitar `json_schema`, tente `function_calling` ou `json_mode`. O modelo escolhido precisa suportar a modalidade e responder em português.

### Embeddings em nuvem (opcional)

```env
EMBEDDING_PROVIDER=openai
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_BASE_URL=https://api.openai.com/v1
EMBEDDING_API_KEY=SUA_CHAVE
```

**Importante:** mudar o provedor, modelo ou endpoint de embeddings exige reindexar:

```bash
uv run assistente index
```

Mudar apenas o LLM de geração não exige reindexação. O manifesto registra provedor, modelo, endpoint, dimensão e fingerprint para bloquear combinações incompatíveis.

As chaves são lidas do ambiente/.env e não são gravadas no índice, nos relatórios ou na interface. Ao usar nuvem, a pergunta e os trechos recuperados são enviados ao provedor.

> **Estado do teste em nuvem:** o caminho `openai` foi exercitado de ponta a ponta contra o endpoint `/v1` local do Ollama, tanto para geração quanto para embeddings. Isso valida a integração compatível com OpenAI sem usar a internet. Uma chamada real a um provedor externo depende de chave e de um modelo disponível na conta e não foi executada neste ambiente.

## 🚀 Instalação e execução

### Pré-requisitos

- Python 3.11 ou superior;
- [uv](https://docs.astral.sh/uv/);
- [Ollama](https://ollama.com/) para o modo local;
- Git, se for clonar o repositório.

### 1. Clonar e instalar

```bash
git clone https://github.com/marcofpereira-ai/assistente-corporativo.git
cd assistente-corporativo
uv sync
```

O `uv` é o gerenciador principal. Para ambientes que usam `pip`, o repositório também inclui um `requirements.txt` gerado a partir do lockfile.

Para o modo local, baixe os modelos:

```bash
ollama pull bge-m3
ollama pull qwen2.5:7b
```

Confira a base:

```bash
uv run assistente validate
uv run assistente index
```

O comando `validate` mostra as métricas e alertas da auditoria; `index` cria `artifacts/index/index.faiss` e `artifacts/index/metadata.json`.

### 2. Perguntar pela CLI

```bash
uv run assistente ask "Qual é o limite diário de reembolso para despesas com alimentação?"
uv run assistente ask "A empresa permite levar acompanhante?" --show-retrieval
uv run assistente ask "Quais os limites de hospedagem e alimentação?" --top-k 5
```

A resposta normal mostra a resposta e as fontes. `--show-retrieval` exibe os chunks recuperados com pontuação; `--json` devolve o resultado estruturado.

### 3. Abrir a interface

```bash
uv run streamlit run app.py
```

### 4. Avaliar

```bash
uv run assistente evaluate
```

O comando executa as 11 perguntas de `evaluation/golden_set.json`, grava `evaluation/results/latest.json` e gera o relatório [docs/testes-e-avaliacao.md](docs/testes-e-avaliacao.md). Para comparar outro provedor, rode com o `.env` correspondente e redirecione os arquivos:

```bash
uv run assistente evaluate --output docs/testes-nuvem.md --json-output evaluation/results/cloud.json
```

## 📊 Resultados da avaliação

A execução registrada em [docs/testes-e-avaliacao.md](docs/testes-e-avaliacao.md) obteve:

| Métrica | Resultado |
|---|---|
| Casos avaliados | 11 |
| Perguntas respondíveis | 8 |
| Chunks esperados recuperados (Hit@K) | **8/8 (100%)** |
| Recall médio dos chunks esperados | **100%** |
| Recusas corretas | **3/3 (100%)** |
| Citações válidas | **11/11 (100%)** |
| Erros de execução | 0 |

A avaliação automática verifica recuperação, recusa e validade dos IDs das fontes. A qualidade semântica é avaliada em revisão qualitativa registrada em `evaluation/qualitative_review.json` e incorporada ao relatório. As métricas não substituem a análise do conteúdo: uma resposta pode citar um chunk e ainda omitir uma condição relevante.

Na revisão qualitativa, 7 respostas foram aprovadas e 4 foram aprovadas com ressalva de completude (q03, q04, q05 e q09): os núcleos das respostas e as fontes estavam corretos, mas algumas condições ou totais não foram explicitados no texto. Essas condições estavam disponíveis nos chunks recuperados e aparecem na interface. O registro completo está no relatório de avaliação.

As 11 perguntas incluem os 9 exemplos do desafio e dois controles negativos: prazo para férias e auxílio para trabalho remoto. Os casos estão em [evaluation/golden_set.json](evaluation/golden_set.json).

## 🧪 Testes

```bash
uv run pytest tests/unit -q
uv run pytest -m integration -q
uv run ruff check src app.py tests
```

- **Unitários (44):** documentos, normalização, qualidade, índice, recuperação, grafo, citações, fallback, configuração, prompts e avaliação.
- **Integração (2):** requer Ollama local com `bge-m3` e `qwen2.5:7b`; é ignorada automaticamente quando os modelos não estão disponíveis.
- **CI:** o workflow em [.github/workflows/ci.yml](.github/workflows/ci.yml) executa lint e testes unitários em Python 3.11.

A suíte local completa passou com 46 testes, incluindo as duas integrações com Ollama. Os 44 testes unitários também foram executados em Python 3.11.6 em um ambiente separado.

## 📂 Estrutura do projeto

```text
assistente-corporativo/
├── AGENTS.md                     # regras de engenharia para agentes de IA
├── app.py
├── chunks/                       # 15 arquivos originais
├── evaluation/
│   ├── golden_set.json
│   ├── qualitative_review.json
│   └── results/latest.json
├── docs/
│   ├── images/
│   │   ├── interface.png
│   │   └── social-preview.png
│   ├── diagnostico-base.md
│   ├── arquitetura-e-decisoes.md
│   ├── testes-e-avaliacao.md
│   ├── RELATORIO_EXECUTIVO.md
│   ├── GITHUB_ABOUT.md
│   └── plans/
├── src/assistente_corporativo/
│   ├── documents.py              # tratamento e qualidade da base
│   ├── embeddings.py             # Ollama / OpenAI-compatible
│   ├── vector_store.py           # FAISS + manifesto
│   ├── indexing.py
│   ├── retrieval.py
│   ├── prompts.py
│   ├── generation.py
│   ├── graph.py                  # LangGraph
│   ├── engine.py
│   ├── evaluation.py
│   ├── cli.py
│   └── ui.py
├── tests/unit/
├── tests/integration/
├── .env.example
├── .github/workflows/ci.yml
├── LICENSE
├── pyproject.toml
├── requirements.txt
└── uv.lock
```

`artifacts/` é gerado pela indexação e não é versionado. `evaluation/results/latest.json` e o relatório em `docs/` são mantidos como evidência reproduzível.

## 🤖 Uso de IA

O desenvolvimento foi conduzido com apoio de agente de IA, com requisitos, decisões e limitações registrados em `docs/`. A entrega foi validada por execução local dos modelos, testes automatizados, avaliação reproduzível e revisão qualitativa registrada. Nenhum dado pessoal real foi utilizado.

## 🧭 Limitações e próximos passos

Limitações atuais:

- não há metadados de versão, vigência ou área responsável pela política;
- não há verificação de fidelidade que faça entailment completo de cada afirmação;
- não há memória de conversa, autenticação ou controle de uso;
- a execução real em nuvem depende de chave e modelo compatíveis;
- o reranking não foi implementado;
- a base é pequena e os resultados não devem ser generalizados para políticas maiores sem nova avaliação.

Sugestões de evolução, em ordem de valor:

1. **Verificação de fidelidade (groundedness):** um nó que confirme se cada afirmação está sustentada nos trechos e redirecione para fallback/regeneração.
2. **Recuperação híbrida BM25 + vetorial:** útil para valores, prazos e termos exatos; comparar com a linha de base antes de adotar.
3. **Feedback e ampliação da avaliação:** registrar correções e novas perguntas, com revisão periódica.
4. **Docker/deploy:** com embeddings em nuvem, autenticação e gestão de segredos.
5. **Atualização versionada da política:** com data de vigência e diff de chunks.

## 📚 Documentação relacionada

- [Relatório executivo da entrega](docs/RELATORIO_EXECUTIVO.md)
- [Diagnóstico e tratamento da base](docs/diagnostico-base.md)
- [Arquitetura e decisões técnicas](docs/arquitetura-e-decisoes.md)
- [Evidências de teste e avaliação](docs/testes-e-avaliacao.md)
- [Configuração de About e topics do GitHub](docs/GITHUB_ABOUT.md)
- [Regras de engenharia para agentes de IA](AGENTS.md)
- [Plano inicial de projeto](docs/plans/2026-12-31-assistente-corporativo.md)
- [Instruções originais do desafio](https://github.com/LucasKiraly/fast-track-ia-t1/tree/main/desafios/assistente-corporativo)

## 👤 Autor

**Marco Pereira** — [github.com/marcofpereira-ai](https://github.com/marcofpereira-ai)  
Projeto educacional desenvolvido para o Desafio 2 do Fast Track IA T1.

## 📄 Licença

Distribuído sob a licença **MIT**. Consulte [LICENSE](LICENSE).
