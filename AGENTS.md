# AGENTS.md — Regras de engenharia para agentes de IA

## Contexto obrigatório

Antes de alterar código ou dados, leia:

- [README.md](README.md)
- [docs/arquitetura-e-decisoes.md](docs/arquitetura-e-decisoes.md)
- [docs/diagnostico-base.md](docs/diagnostico-base.md)

O projeto é um assistente RAG sobre uma política **fictícia** de viagens corporativas. Não trate o conteúdo como política real nem use dados pessoais reais.

## Estrutura

| Caminho | Responsabilidade |
|---|---|
| `src/assistente_corporativo/documents.py` | Leitura, validação, metadados e normalização não destrutiva. |
| `embeddings.py` / `vector_store.py` | Provedores de embedding e índice FAISS com manifesto. |
| `retrieval.py` / `generation.py` / `graph.py` | Recuperação, LLM e fluxo LangGraph. |
| `evaluation.py` | Base de avaliação, métricas e evidências. |
| `cli.py` / `ui.py` / `app.py` | CLI e interface Streamlit. |
| `tests/` | Testes unitários e de integração com Ollama. |
| `docs/` | Diagnóstico, arquitetura, evidências e relatório executivo. |

## Regras invioláveis

1. Preserve os 15 arquivos de `chunks/` e o texto original em `Chunk.text`; não faça novo chunking nem reescreva o conteúdo sem alterar o diagnóstico e os registros de qualidade.
2. Nunca versione `.env`, chaves de API, credenciais ou `artifacts/`.
3. Mudar provedor, modelo ou endpoint de embeddings exige reindexação; não contorne a validação do manifesto.
4. Nunca remova a validação de fontes, o fallback ou a proibição de conhecimento externo para “fazer um teste passar”.
5. Não altere os IDs esperados nem os textos dos chunks em `evaluation/golden_set.json` para melhorar métricas.
6. Toda resposta não-fallback precisa usar apenas IDs de chunks recuperados.
7. Documentação e mensagens de interface são em português do Brasil.

## Comandos

```bash
uv sync
uv run assistente validate
uv run assistente index
uv run assistente ask "Qual é o limite diário de alimentação?"
uv run assistente evaluate
uv run streamlit run app.py
uv run pytest -q
uv run ruff check src app.py tests
```

Os testes de integração exigem Ollama local com `bge-m3` e `qwen2.5:7b`; eles são ignorados automaticamente quando os modelos não estão disponíveis. O provedor `openai` pode ser testado contra um endpoint compatível, mas chaves e modelos externos não são versionados.

## Avaliação

Depois de mudar prompt, modelo, Top-K ou recuperação:

1. execute `uv run assistente evaluate`;
2. revise as respostas contra os chunks e as referências;
3. atualize `evaluation/qualitative_review.json` quando a execução mudar;
4. regenere `docs/testes-e-avaliacao.md` se a revisão for atualizada sem nova chamada ao modelo;
5. registre limitações novas no README e no relatório executivo.

## Commits

Use Conventional Commits em português:

- `feat:` nova funcionalidade;
- `fix:` correção de comportamento;
- `docs:` documentação e apresentação;
- `test:` testes;
- `chore:` manutenção, configuração ou CI.

