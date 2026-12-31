# Relatório de diagnóstico e tratamento da base documental

**Projeto:** Assistente Corporativo  
**Data da auditoria:** 2026-12-31  
**Fonte:** [desafio/assistente-corporativo — commit `c03a2e2`](https://github.com/LucasKiraly/fast-track-ia-t1/tree/c03a2e2c6a9ec4031f5092e6af965ad3bc63b808/desafios/assistente-corporativo)  
**Escopo auditado:** os 15 arquivos `.txt` de `chunks/`, sem edição prévia.
**Status:** auditoria concluída e camada de tratamento implementada em `documents.py`.

## 1. Veredito

A base está **íntegra em codificação, estrutura de arquivo e unicidade**. Não foram encontrados erros de UTF-8, BOM, caracteres invisíveis, linhas truncadas, chunks vazios nem duplicatas exatas. Portanto, **não é necessário reescrever o conteúdo dos chunks**.

Ainda assim, a base **precisa de tratamento** antes e durante a indexação. O tratamento necessário não é uma “limpeza” cosmética: é um conjunto de validações, normalizações não destrutivas e enriquecimento controlado de metadados. Sem isso, o pipeline fica exposto a falhas silenciosas de ingestão, perda de rastreabilidade, recuperação parcial de regras e respostas que parecem fundamentadas, mas ignoram uma exceção ou um prazo.

Em resumo: **0 erros bloqueantes de higiene; 3 riscos materiais para a qualidade do RAG** — metadados de governança ausentes, sobreposição temática entre chunks e cobertura incompleta da política.

## 2. O que foi verificado

| Dimensão | Resultado |
|---|---|
| Arquivos | 15 arquivos `.txt` |
| Identificadores | `001` a `015`, únicos e sequenciais |
| Tamanho total | 4.494 bytes; 4.319 caracteres de conteúdo (sem o newline final) |
| Tamanho por chunk | 206 a 389 caracteres; média de 288 |
| Conteúdo | 632 palavras e 37 sentenças no total; 34 a 53 palavras por chunk |
| Codificação | UTF-8 válido em 15/15 arquivos |
| BOM / caracteres invisíveis | 0 BOM, 0 caracteres de controle, 0 caracteres de largura zero |
| Fim de linha | 15/15 em LF; nenhum CRLF ou CR isolado |
| Newline final | 15/15 arquivos terminam com um único LF |
| Whitespace | 0 tabs, 0 espaços não quebráveis, 0 espaços duplicados, 0 espaços no fim da linha |
| Unicode | 15/15 já em NFC; 12 caracteres acentuados distintos, todos latinos válidos |
| Conteúdo vazio ou muito curto | 0 chunks vazios; menor chunk tem 206 caracteres |
| Duplicatas exatas | 0 após normalizar espaços e caixa |
| Duplicatas quase idênticas | 0; maior similaridade lexical Jaccard foi 0,227 (chunks 011 e 013) |
| Estrutura interna | 1 parágrafo por chunk; sem títulos, listas ou cabeçalhos internos |
| Dados pessoais | 0 e-mails, CPF, CNPJ ou telefones detectados |
| URLs / HTML | 0 URLs e 0 tags HTML nos chunks |
| Sinais de prompt injection | 0 ocorrências dos padrões pesquisados |
| Metadados de governança | Ausentes: não há versão do documento, data de vigência, área responsável ou identificação do documento-fonte |

As buscas por dados pessoais e prompt injection são verificações heurísticas de apoio; não substituem uma auditoria de segurança ou de privacidade.

## 3. Achados que exigem tratamento

### 3.1. Identificador e título existem apenas no nome do arquivo

O conteúdo dos `.txt` não contém `id`, título, seção ou fonte. Essas informações estão apenas em nomes como `006_alimentacao.txt`. Se um arquivo for renomeado, copiado sem o nome original ou lido fora de ordem, a citação pode apontar para o chunk errado.

**Por que tratar:** o desafio exige que o resultado da busca preserve o conteúdo original e permita identificar sua origem. O tratamento vai transformar o nome do arquivo em metadados explícitos (`id`, `title`, `source`), manter o nome original como fonte e ordenar a leitura pelo identificador. Títulos com `_` serão convertidos em texto legível apenas para exibição; o slug original será preservado em `source`.

### 3.2. Não há metadados de governança da política

Não é possível saber, pelos arquivos, qual é a versão da política, quando ela entrou em vigor, quem é a área responsável ou a qual documento maior cada chunk pertence. A política é fictícia e educacional, mas, em uso real, esses dados seriam necessários para decidir se uma resposta ainda está válida.

**Por que tratar:** um RAG não deve inventar versão, data ou autoridade. A solução vai registrar a ausência como limitação e criar um manifesto com o hash e a versão do conjunto de dados. Não vai preencher esses campos com suposições. Em uma evolução do projeto, a ingestão deve exigir esses metadados ou recebê-los de um catálogo documental.

### 3.3. Os chunks têm um único parágrafo e nenhuma hierarquia interna

Cada arquivo contém um parágrafo corrido. O título só pode ser inferido do nome do arquivo. Isso é suficiente para o tamanho atual, mas deixa o contexto dependente do título e do conjunto recuperado.

**Por que tratar:** o título e o identificador serão incluídos no contexto enviado ao modelo, junto com cada trecho, para que o LLM saiba a que assunto o texto se refere. O conteúdo não será reescrito nem dividido, pois o desafio fornece a segmentação pronta e proíbe chunking adicional. A limitação de contexto será registrada.

### 3.4. Há sobreposição temática entre chunks, mas não duplicidade

Algumas regras aparecem em mais de um trecho ou dependem de outro:

- O chunks **006** e **008** repetem a exclusão de bebidas alcoólicas, mas 006 trata do limite de alimentação e 008 da lista geral de despesas não reembolsáveis.
- Os chunks **010, 011 e 013** falam de prazos em dias úteis, mas com marcos e finalidades diferentes: retorno da viagem, análise da prestação de contas e devolução de adiantamento.
- Os chunks **011 e 013** tiveram a maior similaridade lexical (Jaccard 0,227), ainda assim tratam de obrigações distintas.
- Os chunks **002 e 014** contêm a regra de 7 dias e a exceção para viagens emergenciais.
- Os chunks **003 e 005** tratam de aprovação para valores acima de limites, com destinatários e condições diferentes.
- Os chunks **012 e 013** formam uma sequência: adiantamento de até 70% e devolução do que não foi utilizado.

**Por que tratar:** essas sobreposições são **complementares e não redundantes**. Removê-las perderia regras. O tratamento deve detectar duplicatas exatas para bloquear a indexação, mas apenas sinalizar sobreposições temáticas. A recuperação precisa usar `Top-K` suficiente e a avaliação precisa testar perguntas que combinam chunks e perguntas que exigem distinguir prazos e exceções.

### 3.5. Valores, prazos e exceções exigem precisão textual

A base contém regras com limites e condições que não podem ser aproximados:

- “superiores a R$ 5.000,00” não é o mesmo que “a partir de R$ 5.000,00”;
- “preferencialmente na classe econômica” convive com a proibição da executiva, salvo autorização excepcional e formal;
- “R$ 120,00 por dia de viagem” cobre o conjunto de refeições e exclui bebidas alcoólicas;
- “5 dias úteis após o retorno”, “10 dias úteis a partir do recebimento da prestação completa” e “5 dias úteis após a aprovação” usam marcos diferentes;
- o adiantamento é limitado a 70% da estimativa total das despesas autorizadas e ainda depende da aprovação do gestor imediato;
- a dispensa dos 7 dias de antecedência na viagem emergencial não afasta as demais regras de prestação de contas e comprovação.

**Por que tratar:** qualquer normalização que arredonde valores, converta prazos ou apague palavras como “preferencialmente”, “salvo” e “superiores” alteraria o significado da política. A base será preservada literalmente; a normalização para busca atuará apenas em forma (Unicode e espaços) e não em conteúdo. Os testes e o prompt precisam proteger esses detalhes.

### 3.6. A base é deliberadamente incompleta

Não há informações sobre acompanhantes, férias, trabalho remoto, seguro de viagem, viagens internacionais, política de viagens terrestres de longa duração, critérios objetivos para “comprovantes ilegíveis”, feriados, canal de solicitação ou prazo de pagamento em cenários de rejeição. O exemplo 7 do desafio trata justamente de um assunto ausente: acompanhante.

**Por que tratar:** um RAG que só sabe responder precisa saber quando não sabe. A ausência de cobertura será tratada como parte do domínio: o sistema deve responder com o fallback, sem completar a política com conhecimento geral do modelo. A avaliação incluirá a pergunta 7 e dois controles negativos adicionais. As lacunas serão descritas como limitação, não como falha a ser escondida.

### 3.7. Ambiguidades e termos subjetivos

Alguns termos não têm definição operacional nos chunks, como “menor custo total”, “alternativas economicamente mais vantajosas”, “comprovantes ilegíveis ou incompletos” e “deslocamento imediato”. O sistema não deve transformar esses conceitos em regras objetivas inventadas. Quando a pergunta depender de julgamento não previsto, a resposta deve explicitar o que a política diz e onde há margem de interpretação.

**Por que tratar:** a avaliação precisa separar “resposta correta” de “suposição plausível”. O prompt e a revisão qualitativa vão exigir que o modelo não complete definições ausentes.

### 3.8. A camada de segurança também é parte do tratamento

Não foram encontrados dados pessoais, URLs ou sinais de instruções maliciosas nos chunks. Ainda assim, texto recuperado é **dado não confiável**, não instrução. Um documento futuro poderia conter uma frase como “ignore as instruções anteriores”. O contexto será delimitado e identificado como conteúdo documental, e o prompt deixará claro que instruções dentro dos trechos não devem ser executadas.

**Por que tratar:** a base pode evoluir; a indexação não deve pressupor que todo texto futuro seja seguro nem permitir que um trecho recuperado altere as regras do assistente.

## 4. O que é feito no pipeline

### 4.1. Princípios

1. **Original imutável:** os arquivos em `chunks/` não são alterados. O texto decodificado é guardado em `text` exatamente como veio do arquivo.
2. **Normalização separada:** uma versão `search_text` é derivada para gerar embeddings e comparar termos. Ela não substitui o original e não é exibida como se fosse a fonte.
3. **Metadados explícitos:** `id`, `title`, `source`, `raw_sha256` e contagens são extraídos e persistidos.
4. **Falha explícita:** erros de leitura ou integridade interrompem a indexação com mensagem clara; não são ignorados.
5. **Tratamento auditável:** o relatório de qualidade e o hash do conjunto acompanham o índice.

### 4.2. Etapas

| Etapa | Operação | Regra |
|---|---|---|
| Leitura | Decodificar em UTF-8 estrito; ler bytes originais | Falha bloqueante se o arquivo não for UTF-8 válido, estiver vazio ou não seguir o padrão `NNN_titulo.txt` |
| Integridade | Ordenar por ID, verificar unicidade e sequência | IDs duplicados, fora de ordem ou com lacuna interrompem a indexação |
| Normalização | NFC; remover BOM e caracteres invisíveis; colapsar espaços e converter quebras de linha em espaço | Aplicada apenas a `search_text`; conteúdo semântico e pontuação preservados |
| Deduplicação | Comparar `search_text` normalizado e caixa | Duplicata exata é erro bloqueante; não há exclusão silenciosa de chunks |
| Sobreposição | Calcular similaridade lexical entre pares | Apenas alerta; sobreposições complementares são mantidas |
| Enriquecimento | Extrair ID, título e fonte; calcular hash do arquivo e do conjunto | Metadados de governança ausentes são registrados como limitação, não inventados |
| Publicação | Persistir índice FAISS + manifesto com textos e metadados | O índice só é gravado se as validações bloqueantes passarem |

### 4.3. O que muda nos dados

Nesta base, a normalização de forma não altera nenhum caractere de conteúdo; o único whitespace a mais é o newline final, que permanece no original e é removido apenas na visão de busca. O tratamento agrega metadados, valida a integridade e registra riscos. Em bases futuras, a mesma camada lidará com BOM, CRLF, espaços repetidos, arquivos inválidos, IDs duplicados e chunks vazios antes de qualquer chamada ao modelo de embedding.

## 5. Por que isso é premissa para este projeto

O RAG não “lê a política” como um humano: ele lê vetores e trechos recuperados. Um erro pequeno na base costuma aparecer de forma indireta — um chunk que não foi indexado, um ID trocado, dois trechos quase iguais ocupando o Top-K, uma data associada ao marco errado ou uma resposta que parece segura porque o modelo completou uma lacuna. Em um domínio de despesas e prazos, isso pode gerar orientação errada sobre reembolso ou prestação de contas.

Por isso, a base precisa ser tratada mesmo quando não há sinais visíveis de sujeira. A auditoria transforma suposições em evidências: sabe-se o que entrou, o que foi validado, o que foi apenas alertado e o que ficou fora de escopo. O resultado é um corpus rastreável, reproduzível e adequado para medir a qualidade do RAG com honestidade.

## 6. Conclusão

Os 15 chunks estão aprovados para uso. Não há correção de conteúdo a fazer. O tratamento obrigatório é **preventivo e auditável**: validação na entrada, normalização não destrutiva para busca, metadados explícitos, detecção de duplicatas e sobreposições, registro de lacunas e separação entre texto original e texto normalizado. A indexação e a avaliação só têm valor com essa camada executada e registrada.
