# Configuração do repositório no GitHub

Use este documento para manter a apresentação pública do projeto alinhada ao conteúdo do README.

## 📝 Descrição curta (campo About)

> Assistente RAG com LangGraph para políticas de viagens corporativas: tratamento de dados, FAISS, citações verificáveis, fallback seguro e interface Streamlit.

**Tamanho:** 158 caracteres.

## 🏷️ Topics recomendados

```text
rag, langgraph, langchain, faiss, ollama, openai, streamlit, python, llm, retrieval-augmented-generation, data-quality
```

## ⚙️ Comando `gh repo edit`

Depois de autenticar com `gh auth login`:

```bash
gh repo edit marcofpereira-ai/assistente-corporativo \
  --description "Assistente RAG com LangGraph para políticas de viagens corporativas: tratamento de dados, FAISS, citações verificáveis, fallback seguro e interface Streamlit." \
  --add-topic rag \
  --add-topic langgraph \
  --add-topic langchain \
  --add-topic faiss \
  --add-topic ollama \
  --add-topic openai \
  --add-topic streamlit \
  --add-topic python \
  --add-topic llm \
  --add-topic retrieval-augmented-generation \
  --add-topic data-quality
```

## ✅ Checklist de apresentação

- [x] Descrição e topics preenchidos no About.
- [x] Workflow **CI** com badge verde no README.
- [ ] Social preview configurado com `docs/images/social-preview.png` (1280 × 640).
- [ ] Branch `main` protegida com exigência de CI verde.
- [x] Nenhum segredo ou arquivo `.env` versionado.
- [x] Repositório público com licença MIT.

## 🔗 Links úteis

- **Repositório:** https://github.com/marcofpereira-ai/assistente-corporativo
- **Actions:** https://github.com/marcofpereira-ai/assistente-corporativo/actions
- **Relatório de avaliação:** `docs/testes-e-avaliacao.md`
- **Diagnóstico da base:** `docs/diagnostico-base.md`
- **Relatório executivo:** `docs/RELATORIO_EXECUTIVO.md`
