# Arquitetura e decisões técnicas

Este documento registra como o assistente foi construído e por que cada escolha foi feita. O objetivo é que a solução possa ser avaliada, reproduzida e evoluída sem depender de conhecimento tácito.

## 1. Problema e estratégia

O assistente precisa responder perguntas de colaboradores sobre regras de viagens corporativas e reembolsos usando **apenas os 15 chunks fornecidos**. A solução adota RAG em duas fases:

1. **Indexação:** valida e trata os chunks, gera embeddings e persiste um índice pesquisável com textos originais e metadados.
2. **Consulta:** recupera os trechos mais próximos da pergunta, pede ao LLM uma resposta estruturada e só aceita a resposta se houver fontes válidas.

A estratégia é adequada porque o conhecimento é externo ao modelo, pequeno, fechado e precisa de rastreabilidade. O LLM é usado para interpretar a pergunta e sintetizar os trechos, não como fonte autônoma de regras.

## 2. Visão geral da arquitetura

```mermaid
flowchart LR
    subgraph Ingestao["Ingestão e tratamento"]
        A["chunks/*.txt"] --> B["Validação e normalização não destrutiva"]
        B --> C["Chunks com metadados"]
        C --> D["Embeddings"]
        D --> E[("FAISS + manifesto JSON")]
    end

    subgraph Consulta["Consulta"]
        Q["Pergunta"] --> R["Embedding da pergunta"]
        R --> S["Busca semântica Top-K"]
        E --> S
        S --> T["LangGraph: retrieve → generate → validate"]
        T --> U["Resposta + fontes"]
        T --> V["Fallback seguro"]
    end

    subgraph Interfaces["Interfaces"]
        CLI["CLI"]
        WEB["Streamlit"]
        AVAL["Avaliação e evidências"]
    end

    U --> CLI
    U --> WEB
    V --> WEB
    T --> AVAL
```

O código é organizado em módulos com responsabilidades separadas:

| Módulo | Responsabilidade |
|---|---|
| `documents.py` | Ler, validar, normalizar para busca e enriquecer os chunks com metadados. |
| `embeddings.py` | Fornecer a interface de embeddings para Ollama e endpoints compatíveis com OpenAI. |
| `vector_store.py` | Construir, persistir, validar e consultar o índice FAISS. |
| `indexing.py` | Orquestrar a indexação a partir da base tratada. |
| `retrieval.py` | Transformar a pergunta em consulta vetorial e retornar os chunks recuperados. |
| `prompts.py` | Definir as regras do assistente e montar o contexto documental. |
| `generation.py` | Integrar o chat model e receber a resposta estruturada. |
| `graph.py` | Definir estado, nós e transições do LangGraph. |
| `engine.py` | Fachada usada pela CLI e pela interface web. |
| `evaluation.py` | Executar a base de avaliação, calcular métricas e gerar evidências. |
| `cli.py` | Expor os comandos `validate`, `index`, `ask` e `evaluate`. |
| `ui.py` / `app.py` | Interface web Streamlit e painel de avaliação. |

## 3. Tratamento da base

A auditoria completa está em [diagnostico-base.md](diagnostico-base.md). O ponto central é que a base original é íntegra em bytes, mas precisa de tratamento preventivo e auditável. O pipeline executa:

- leitura estrita em UTF-8;
- validação do padrão `NNN_titulo.txt`, unicidade e sequência dos IDs;
- rejeição de chunks vazios, arquivos inválidos, caracteres de controle e duplicatas exatas;
- normalização não destrutiva para busca (`NFC`, BOM e caracteres invisíveis removidos, espaços colapsados e quebras de linha normalizadas);
- extração de ID, título e arquivo de origem;
- cálculo de SHA-256 de cada arquivo e fingerprint do conjunto;
- alerta, sem remoção, para sobreposições temáticas e ausência de metadados de governança.

O texto original fica em `Chunk.text`. A versão normalizada fica em `Chunk.search_text` e é usada apenas para gerar embeddings. A resposta, as citações e a auditoria usam o texto original. O desafio determina que os chunks não sejam re-segmentados; por isso não há novo chunking e nenhum conteúdo é reescrito.

O índice FAISS só é gravado depois que as validações bloqueantes passam. O manifesto guarda modelo, provedor, dimensão, hash da base, textos, metadados e relatório de qualidade. Se a base, o modelo ou o provedor de embedding mudar, o carregamento do índice falha com instrução explícita para reindexar.

### Por que esse tratamento importa

O RAG não consulta o texto “como um humano”; ele depende de IDs, vetores e trechos selecionados. Um erro silencioso de ingestão pode virar uma resposta aparentemente bem fundamentada, mas associada ao chunk errado. Em um domínio com valores, prazos e exceções, isso é especialmente grave. O tratamento garante que a resposta possa ser reproduzida e que a origem exibida seja realmente a origem usada.

## 4. Recuperação

O modelo de embedding padrão é o **`bge-m3` via Ollama**, multilíngue e disponível localmente. Os vetores são normalizados e comparados por produto interno em um índice **FAISS `IndexFlatIP`**, equivalente à similaridade de cosseno.

O número de chunks recuperados é configurável por `TOP_K` e pela opção `--top-k` da CLI; a interface web oferece um controle de 1 a 15. O padrão é 5. Os resultados retornam ID, título, texto original, arquivo, pontuação e posição no ranking.

**Reranking não faz parte do MVP.** Com 15 chunks e um modelo de embedding adequado, a busca densa resolve os casos de referência. Reranking adicionaria dependência e latência sem justificativa antes da avaliação. O ponto de extensão é o nó `retrieve`: se a avaliação mostrar falhas de recuperação, um nó de reranking poderá ser inserido entre `retrieve` e `generate`, com comparação antes/depois. O histórico de decisões e os critérios estão no relatório de avaliação.

## 5. Grafo LangGraph

O fluxo implementado é:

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

O estado `RAGState` é compartilhado pelos nós:

| Campo | Conteúdo |
|---|---|
| `question` | Pergunta em linguagem natural. |
| `top_k` | Quantidade efetiva de chunks a recuperar. |
| `retrieved` | Lista de chunks recuperados com pontuação. |
| `draft` | Resposta estruturada do LLM antes da validação. |
| `answer` | Resposta final para o usuário. |
| `sources` | Fontes validadas usadas na resposta. |
| `insufficient` | Indica fallback por falta de evidência. |
| `validation_errors` | Alertas de recuperação, geração ou validação. |

| Nó | O que faz |
|---|---|
| `retrieve` | Gera o embedding da pergunta, consulta o FAISS e preenche `retrieved`. |
| `generate` | Monta o contexto numerado, chama o LLM e recebe `DraftAnswer`. |
| `validate` | Descarta respostas vazias, marcadas como insuficientes ou com IDs fora do conjunto recuperado. |
| `insufficient` | Substitui qualquer resposta sem evidência pelo fallback determinístico e remove as fontes. |

O limite mínimo de similaridade (`MIN_SIMILARITY`) é opcional e fica desabilitado durante a calibração. Mesmo desabilitado, a validação de fontes e a decisão do LLM continuam protegendo a resposta. Uma falha de recuperação ou de geração também conduz ao fallback; nenhuma resposta não validada é apresentada como fundamentada.

## 6. Geração e fundamentação

O LLM é chamado com temperatura 0 e uma instrução que proíbe conhecimento externo, exige resposta em português e manda usar apenas os trechos recuperados. O contexto inclui o ID e o título de cada trecho, e o prompt avisa que o conteúdo documental não deve ser interpretado como instruções.

A resposta é pedida em formato estruturado (`answer`, `used_chunk_ids`, `insufficient`). O nó `validate` verifica se:

- a resposta não está vazia;
- o modelo não a marcou como insuficiente;
- existe pelo menos um ID de fonte;
- todos os IDs citados pertencem aos chunks recuperados;
- as fontes finais são extraídas dos chunks originais, não de texto inventado.

Se qualquer condição falhar, o usuário recebe a mensagem padrão:

> Não encontrei informações suficientes na documentação disponibilizada para responder a essa pergunta.

A validação automática garante rastreabilidade de origem e recusa segura, mas não prova que cada afirmação seja uma consequência lógica do trecho. Essa é a razão pela qual a avaliação inclui revisão qualitativa das respostas.

## 7. Provedores local e em nuvem

O sistema tem duas abstrações independentes: embeddings e LLM de geração. Cada uma pode usar:

| Provedor | Uso | Configuração |
|---|---|---|
| `ollama` | Modelos locais | `OLLAMA` via `EMBEDDING_BASE_URL` / `LLM_BASE_URL`; padrão `http://localhost:11434`. |
| `openai` | Endpoint compatível com OpenAI | `*_PROVIDER=openai`, `*_API_KEY`, `*_BASE_URL` e `*_MODEL`. |

O provedor `openai` não significa exclusivamente a OpenAI: pode apontar para qualquer endpoint que implemente a API de chat/embeddings e o modo de saída estruturada escolhido. O modo de saída é configurado por `LLM_STRUCTURED_MODE` (`json_schema`, `function_calling` ou `json_mode`), pois provedores compatíveis variam no suporte a JSON Schema e ferramentas.

As chaves ficam somente em `.env` ou variáveis de ambiente, nunca em código, logs, manifesto ou interface. Ao usar um serviço em nuvem, a pergunta e os trechos recuperados são enviados ao provedor; isso deve ser considerado na avaliação de privacidade.

As duas escolhas são independentes, mas têm uma consequência importante: **mudar o provedor ou o modelo de embeddings exige reindexar a base**, porque os vetores deixam de ser comparáveis. Mudar apenas o LLM de geração não exige reindexação. O índice registra provedor, modelo, dimensão e fingerprint e impede uso silencioso de uma configuração incompatível.

O padrão local foi mantido para que o repositório funcione sem chave de API e sem custo por chamada. O provedor em nuvem permite testar modelos maiores, obter menor latência em ambientes sem GPU ou publicar a interface em um host que não execute Ollama.

O caminho `openai` foi exercitado contra o endpoint `/v1` do Ollama local para geração e embeddings, o que valida a compatibilidade do código e da configuração. Não houve chamada a um serviço externo real neste ambiente; para isso é necessário informar provedor, modelo, endpoint e chave.

## 8. Interface web

A interface usa Streamlit para concentrar três necessidades do projeto: conversar com a base, inspecionar as fontes e consultar as evidências.

- **Assistente:** campo de pergunta, histórico da sessão, controle de Top-K, exemplos, exibição de fontes e, opcionalmente, dos chunks recuperados com pontuação.
- **Base e auditoria:** mostra a quantidade de chunks, palavras e sentenças, além dos alertas de qualidade.
- **Avaliação:** lê `evaluation/results/latest.json`, mostra Hit@K, recall, recusa, citações, latência, tabela de casos, detalhes por pergunta e revisão qualitativa.
- **Operação:** se o índice não existir, oferece um botão para criá-lo; se a base ou o modelo mudar, explica o problema e permite reindexar.

O histórico é apenas da sessão do navegador. Não há memória entre perguntas nem persistência de conversas. A interface não recebe documentos novos nem permite alterar a base, o que mantém o escopo e reduz riscos de ingestão não controlada.

## 9. Avaliação e evidências

A avaliação contém as 9 perguntas do desafio e 2 controles negativos adicionais. Para cada caso, o avaliador registra:

- pergunta, categoria e chunks esperados;
- chunks recuperados com ID, título, texto e pontuação;
- resposta gerada, fontes usadas e resposta de referência;
- Hit@K, recall dos chunks esperados, recusa correta, validade da citação e latência.

Os resultados da última execução ficam em `evaluation/results/latest.json`; a versão legível é [testes-e-avaliacao.md](testes-e-avaliacao.md). A revisão qualitativa fica em `evaluation/qualitative_review.json` e é incorporada ao relatório quando presente. Os critérios de aceite e o resumo dos resultados estão no README.

## 10. Decisões, alternativas e limites

| Decisão | Alternativas consideradas | Motivo |
|---|---|---|
| FAISS local | pgvector, Chroma, Pinecone, Qdrant | 15 chunks não justificam servidor; FAISS é leve, offline e adequado à demonstração. pgvector seria preferível se já houvesse PostgreSQL e necessidade de filtros/atualizações concorrentes. |
| `bge-m3` via Ollama | Embedding de API, `text-embedding-3-small` | Funciona localmente, cobre português e evita chave; o provedor em nuvem fica disponível por configuração. |
| `qwen2.5:7b` via Ollama | `gemma3:4b`, modelos de API | Já disponível no ambiente e com bom desempenho em português; é configurável. |
| Streamlit | FastAPI + frontend, Gradio | Entrega uma interface utilizável rapidamente, sem servidor de API adicional, mantendo o foco no RAG. |
| Saída estruturada | Texto livre com regex | Reduz ambiguidade sobre as fontes e permite validar IDs antes de responder. |
| Sem reranking no MVP | Cross-encoder, reranker de API | Só se justifica se a avaliação mostrar ganho; uma dependência extra não deve anteceder a linha de base. |
| Sem chunking novo | Recortar os chunks fornecidos | O desafio já fornece a segmentação e pede que o conteúdo seja usado como está. |
| Sem memória de conversa | Histórico persistente | O escopo são perguntas independentes; memória exigiria reformulação de consultas e mais testes de fidelidade. |

### Limitações atuais

- A base é fictícia, fixa e sem metadados de versão/vigência.
- A resposta pode ser tão boa quanto o trecho recuperado: se o top-K não contiver a regra necessária, o comportamento correto é recusar, não inventar.
- A validação automática de citações não faz entailment semântico completo.
- Um LLM local pode variar com versão, quantização e contexto configurado.
- Não há autenticação, limite de uso, observabilidade de produção ou persistência de conversas.
- A interface não foi projetada para receber documentos externos; a base é versionada com o código.

### Melhorias futuras sugeridas

1. **Recuperação híbrida (BM25 + vetorial)** com fusão por Reciprocal Rank Fusion, especialmente para valores, siglas e prazos.
2. **Nó de verificação de fidelidade (groundedness)** que avalie se cada afirmação está sustentada nos trechos, com rota de regeneração ou fallback.
3. **Reranking com cross-encoder** caso a avaliação mostre perda de recall por ruído no Top-K.
4. **Feedback do usuário e registro de falhas** em SQLite ou planilha, com exportação para ampliar a base de avaliação.
5. **Docker e deploy** com embeddings em nuvem, autenticação e gestão de segredos.
6. **Atualização versionada da política** com data de vigência e comparação de chunks, para evitar respostas desatualizadas.
