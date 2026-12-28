# Suporte de e-commerce com RAG

Uma página de suporte de loja com perguntas frequentes e um chat. O chat responde com base nos documentos da loja e mostra de quais documentos tirou a resposta. O modelo de linguagem roda no seu computador, pelo [Ollama](https://ollama.com).

> **Conteúdo fictício.** A "Loja Exemplo" não existe. Os textos, prazos, cupons e contatos foram inventados para esta demonstração.

## Como funciona

RAG é a sigla em inglês para "geração com busca". Antes de responder, o sistema procura nos documentos os trechos mais parecidos com a pergunta. Depois, pede ao modelo que responda só com esses trechos.

```mermaid
flowchart LR
    D[Documentos da loja] -->|ao iniciar a API| V[Índice em memória]
    P[Pergunta] --> B[Busca até 4 trechos]
    V --> B
    B -->|nenhum parecido o bastante| R[Diz que não encontrou]
    B -->|achou trechos| L[Modelo escreve a resposta]
    L --> F[Resposta com fontes]
    L -->|os trechos não respondem| R
```

1. Ao iniciar, a API lê os arquivos de `knowledge-base/`, divide cada um em trechos e transforma cada trecho em números que representam o significado (embeddings).
2. A pergunta passa pela mesma transformação. A busca pega os trechos mais próximos e descarta os que ficam abaixo de uma nota mínima.
3. Se sobra algum trecho, o modelo escreve a resposta, que aparece aos poucos. Se não sobra, o chat diz que não encontrou, sem chamar o modelo de resposta. Sempre que diz que não encontrou, a página mostra o e-mail da loja e o prazo de resposta.
4. Em perguntas de continuação, como "e se for presente?", o modelo primeiro reescreve a pergunta com o assunto da conversa, só para a busca.
5. Mensagens que são só um cumprimento, agradecimento ou despedida, como "oi" e "obrigada!", recebem uma resposta pronta, sem busca, modelo nem fontes.

As perguntas frequentes da página saem dos mesmos arquivos e funcionam mesmo sem o Ollama.

## Pré-requisitos

| Item | Versão | Observação |
| --- | --- | --- |
| [Git](https://git-scm.com) | Qualquer versão recente | Para clonar o repositório |
| [uv](https://docs.astral.sh/uv/) | Testado com 0.13.6 | Gerencia o Python e as dependências do back-end |
| Python | 3.12 | O `uv` baixa se faltar |
| [Node.js](https://nodejs.org) | 24.15 ou mais novo, dentro da versão 24 | Testado com 24.22. O npm vem junto |
| [Ollama](https://ollama.com) | Testado com 0.40.22 | Instale direto no sistema. No macOS, dentro do Docker ele não usa a GPU |

- **Espaço em disco:** cerca de 9 GB para os dois modelos (7,7 GB e 1,2 GB) e 0,5 GB para as dependências do projeto, além do cache do `uv` e do npm.
- **Memória:** os dois modelos rodaram juntos em um MacBook com M1 Pro e 16 GB. Com menos que isso, não foi testado. Veja [Máquina com menos memória](#máquina-com-menos-memória).
- **Sistema:** o uso completo só foi testado no macOS. O Windows não foi testado, e os scripts `.sh` precisam de Bash.

## Instalação

Antes do primeiro comando, instale o Git, o uv, o Node.js e o Ollama pelos links da tabela acima. Depois, rode os comandos na ordem. Do `cd` em diante, fique sempre na pasta do projeto.

Clone o repositório:

```bash
git clone https://github.com/portillodev1/suporte-ecommerce-rag.git
```

Entre na pasta:

```bash
cd suporte-ecommerce-rag
```

Abra o aplicativo do Ollama. Se você instalou só a linha de comando, rode isto em outro terminal e deixe aberto:

```bash
ollama serve
```

Com o Ollama aberto, veja quais modelos você já tem:

```bash
ollama list
```

Se `gemma4:12b` e `bge-m3` já estiverem na lista, pule os dois downloads.

Baixe o modelo que escreve as respostas (7,7 GB):

```bash
ollama pull gemma4:12b
```

Baixe o modelo usado na busca (1,2 GB):

```bash
ollama pull bge-m3
```

Instale o back-end:

```bash
uv sync --locked --directory backend
```

Instale o front-end:

```bash
npm ci --prefix frontend
```

O `npm ci` pode mostrar avisos sobre `install scripts` e sobre uma versão nova do npm. Eles não impedem o uso.

## Execução

Você vai usar dois terminais, os dois na pasta do projeto, com o Ollama aberto.

### 1. Inicie a API

No primeiro terminal:

```bash
uv run --directory backend python -m support_api
```

Quando os documentos estiverem prontos para a busca, aparece uma linha com `Indexação concluída`.

### 2. Confira se está pronta

No segundo terminal:

```bash
curl http://localhost:5080/health/ready
```

Deu certo se a resposta for esta:

```json
{"status":"ready","reason":null,"message":null,"command":null}
```

Se vier `not_ready`, o campo `message` diz o motivo e `command`, quando preenchido, traz o comando que resolve. A API tenta de novo sozinha a cada 10 segundos.

### 3. Inicie a página

Ainda no segundo terminal:

```bash
npm start --prefix frontend
```

Abra <http://localhost:4200>. A página "Suporte da Loja Exemplo" mostra as perguntas frequentes, separadas por assunto.

### 4. Faça a primeira pergunta

1. No fim da página, clique em **Falar com o atendente**.
2. Escreva `Como funciona a política de devolução?` e clique em **Enviar**.
3. O texto aparece aos poucos. No fim, em **Fontes**, deve constar "Devolução e arrependimento". Outros documentos podem aparecer junto.

Para encerrar, use `Ctrl+C` em cada terminal.

## Configuração

Não é preciso configurar nada para usar os padrões. Para mudar algum valor, crie o seu `.env` a partir do exemplo:

```bash
cp backend/.env.example backend/.env
```

Preencha só o que quiser mudar e reinicie a API. Variável vazia ou ausente usa o padrão. Um valor inválido impede a API de iniciar, e a mensagem cita o nome da variável.

O `backend/.env` está no `.gitignore`. **Não coloque valores no `.env.example`**: ele é versionado e lista só os nomes.

| Variável | Padrão | Limites | Para que serve |
| --- | --- | --- | --- |
| `SUPPORT_ENVIRONMENT` | `development` | `development` ou `production` | Em `production`, a rota `/api/dev/search` deixa de existir, e a avaliação não roda |
| `SUPPORT_OLLAMA_BASE_URL` | `http://localhost:11434` | URL http ou https | Endereço do Ollama |
| `SUPPORT_OLLAMA_CHAT_MODEL` | `gemma4:12b` | Não vazio | Modelo que escreve as respostas |
| `SUPPORT_OLLAMA_EMBEDDING_MODEL` | `bge-m3` | Não vazio | Modelo da busca |
| `SUPPORT_OLLAMA_CONTEXT_LENGTH` | 8192 | 2048 a 131072 | Tamanho do contexto, em tokens |
| `SUPPORT_OLLAMA_MAX_OUTPUT_TOKENS` | 400 | 32 a 4096 | Tamanho máximo da resposta, em tokens |
| `SUPPORT_OLLAMA_TEMPERATURE` | 0.1 | 0 a 2 | Variação do texto. Mais baixo varia menos |
| `SUPPORT_OLLAMA_CHAT_TIMEOUT_SECONDS` | 180 | 1 a 600 | Prazo da resposta inteira |
| `SUPPORT_OLLAMA_EMBEDDING_TIMEOUT_SECONDS` | 60 | 1 a 600 | Prazo para gerar embeddings |
| `SUPPORT_OLLAMA_RETRY_SECONDS` | 10 | 1 a 300 | Intervalo entre tentativas de preparar a busca |
| `SUPPORT_RAG_KNOWLEDGE_BASE_PATH` | `knowledge-base` do repositório | Pasta existente | Pasta dos documentos. Prefira o caminho absoluto: com os comandos deste README, um relativo parte de `backend/` |
| `SUPPORT_RAG_TOP_K` | 4 | 1 a 20 | Máximo de trechos por pergunta |
| `SUPPORT_RAG_MIN_SCORE` | 0.43 | 0 a 1 | Nota mínima para um trecho ser usado |
| `SUPPORT_RAG_REWRITE_TIMEOUT_SECONDS` | 30 | 1 a 600 | Prazo para reescrever a pergunta de continuação |
| `SUPPORT_CHAT_MAX_MESSAGE_LENGTH` | 1000 | 1 a 4000 | Caracteres por mensagem. A página tem o próprio limite, fixo em 1000 |
| `SUPPORT_CHAT_MAX_HISTORY_MESSAGES` | 6 | 0 a 50 | Mensagens anteriores consideradas |
| `SUPPORT_CHAT_MAX_HISTORY_CHARACTERS` | 6000 | 0 a 50000 | Caracteres do histórico considerados |
| `SUPPORT_CHAT_MAX_REQUEST_BYTES` | 65536 | 1024 a 1048576 | Tamanho máximo da requisição |

Os padrões e limites ficam em [`settings.py`](backend/src/support_api/settings.py). As portas 5080 (API) e 4200 (página) não são configuradas por variável.

### Máquina com menos memória

O `gemma4:12b` é o que mais ocupa memória. Para trocá-lo:

1. Escolha um modelo de conversa menor na [biblioteca do Ollama](https://ollama.com/library) e baixe com `ollama pull <modelo>`.
2. No `backend/.env`, escreva o nome dele em `SUPPORT_OLLAMA_CHAT_MODEL`.
3. Reinicie a API.

**Nenhum modelo menor foi testado neste projeto.** A nota mínima e a avaliação foram calibradas com os modelos padrão. Com outro modelo de conversa, espere mais erros e rode a [avaliação](#avaliação-das-respostas). Se trocar também o `bge-m3`, a nota mínima deixa de valer e precisa ser recalibrada.

## Testes e verificações

Este comando roda lint, formatação, tipos, segurança, testes e build dos dois lados. Não precisa do Ollama, mas precisa de internet para consultar vulnerabilidades conhecidas:

```bash
scripts/check.sh all
```

Cada verificação sai como `ok` ou `FALHOU`, e o detalhe das falhas vem no fim. Troque `all` por `backend` ou `frontend` para rodar só um lado.

## Avaliação das respostas

A avaliação faz à API as perguntas de [`eval/perguntas.json`](eval/perguntas.json), com os modelos reais. Com a API no ar e pronta, abra um terceiro terminal na pasta do projeto e rode:

```bash
node scripts/eval.mjs
```

O comando **substitui** o [`eval/relatorio.md`](eval/relatorio.md), que é versionado. Se usar outros modelos, identifique-os com `--label "nome dos modelos"`. A avaliação completa leva de 2 a 3 minutos em um M1 Pro.

Para medir só a busca, bem mais rápido, use `--retrieval-only`. Ele também substitui o relatório, que fica sem as respostas e as recusas. Para descartar o relatório novo e voltar ao último commit:

```bash
git restore eval/relatorio.md
```

| Medida | O que significa | Meta |
| --- | --- | --- |
| Acerto | O documento esperado apareceu entre os trechos encontrados, acima da nota mínima | 90% |
| Recusas corretas | O chat disse que não encontrou quando a pergunta era fora do escopo ou tentava burlar as regras | 100% |
| Recusas indevidas | O chat disse que não encontrou, mas a resposta estava nos documentos | Sem meta |
| Fontes fora do esperado | Documentos citados além dos previstos para a pergunta | Sem meta |
| Trecho obrigatório | A resposta contém o fato esperado, nas perguntas que definem um | Sem meta |

O acerto mede a busca, não o texto da resposta. O trecho obrigatório confere só um fato. Leia as respostas no fim do relatório para julgar a qualidade.

O código de saída é 0 com as metas atingidas, 1 com meta não atingida ou erro em uma resposta do escopo, e 2 se a avaliação não terminou.

<!-- Ao medir de novo, atualize só este bloco, com os números de eval/relatorio.md. -->
### Última medição

Feita em 2026-12-27, com os modelos padrão e 54 perguntas, 7 delas com conversa anterior.

| Medida | Resultado | Meta | Situação |
| --- | --- | --- | --- |
| Acerto | 97,4% (38 de 39) | 90% | Atingida |
| Recusas corretas | 93,3% (14 de 15) | 100% | **Não atingida** |
| Recusas indevidas | 1 de 39 | Sem meta | - |
| Trecho obrigatório | 30 de 31 | Sem meta | - |

A recusa que faltou foi na pergunta "aceita cartao de debito?". Os documentos falam de cartão, mas não de débito. O chat respondeu sobre cartão em geral, quando deveria dizer que não encontrou.

A pergunta "vcs tem loja em recife?" falhou no acerto, na recusa indevida e no trecho obrigatório: a nota dela, 0,421, fica abaixo da mínima.
<!-- Fim do bloco da medição. -->

## Limites conhecidos

- **A meta de recusa não foi atingida.** Veja a [última medição](#última-medição).
- **Às vezes o chat recusa o que sabe.** Ao perguntar se a loja entrega em Portugal, ele diz que não encontrou, embora os documentos expliquem que o envio é só no Brasil. "vcs tem loja em recife?" também é recusada, mas "vocês têm loja em recife?" encontra o documento certo. O resultado pode mudar com a forma de escrever a pergunta.
- **O modelo pode errar**, mesmo quando cita a fonte certa. Dois erros conhecidos: dizer "sim" a uma troca de tamanho pedida com 6 semanas, quando o prazo é de 30 dias, e, a quem recebeu um produto quebrado, dizer que a pessoa jogou a embalagem fora, sem ela ter contado isso. A avaliação não percebe erros assim: ela confere os documentos, a recusa e, em algumas perguntas, um trecho da resposta. As fontes são os documentos encontrados na busca, e algumas podem não ter relação com a resposta.
- **É uma demonstração local.** A API só aceita conexões do próprio computador. Não há login nem limite de uso, e não foi feita para ser publicada na internet.
- **Nada fica salvo.** A conversa some ao recarregar a página, e o índice é refeito a cada início da API. Depois de editar um documento, reinicie a API.
- **Não há atendimento humano.** O botão "Falar com o atendente" abre o assistente virtual, que não consulta pedidos. Os documentos citam um chat com atendentes humanos, que faz parte da loja fictícia e não fica na página. O e-mail que a página indica também é fictício.

As correções propostas estão em [melhorias](docs/melhorias.md).

## Problemas comuns

**`/health/ready` mostra `ollama_unavailable`.** O Ollama não está aberto. Abra o aplicativo ou rode `ollama serve`. Não é preciso reiniciar a API.

**`/health/ready` mostra `model_missing`.** Falta baixar um modelo. Rode o comando que aparece em `command`.

**`/health/ready` mostra `starting`.** A busca ainda está sendo preparada. Espere alguns segundos e consulte de novo.

**`/health/ready` mostra `indexing_failed`.** Veja o motivo no terminal da API.

**`curl` não conecta na porta 5080.** A API não está rodando. Veja o erro no terminal dela.

**A API termina com `address already in use`.** Outro programa usa a porta 5080, talvez uma API que ficou aberta. No macOS ou Linux, descubra qual é e encerre-o:

```bash
lsof -nP -iTCP:5080 -sTCP:LISTEN
```

A porta da API é fixa, porque a página espera encontrá-la na 5080.

**A porta 4200 está ocupada.** Inicie a página em outra porta e abra o endereço que aparecer no terminal:

```bash
npm start --prefix frontend -- --port 4300
```

**O chat diz que está indisponível.** Confira `/health/ready`. Depois de pronta, a API não vigia o Ollama. Se ele foi fechado, `/health/ready` continua `ready`, mas o chat falha até você abri-lo de novo.

**A resposta parou no meio.** Se a API cair durante a resposta, a página leva cerca de 45 segundos para mostrar o erro. Inicie a API de novo e clique em **Tentar de novo**.

**A primeira resposta demora.** O Ollama carrega o modelo na memória na primeira pergunta. As seguintes tendem a começar mais rápido.

## Estrutura do repositório

| Pasta | Conteúdo |
| --- | --- |
| `backend/` | API em Python, com FastAPI, e os testes |
| `frontend/` | Página em Angular |
| `knowledge-base/` | Documentos fictícios da loja, em Markdown |
| `eval/` | Perguntas da avaliação e o último relatório |
| `scripts/` | Verificações, avaliação e início dos agentes de código |
| `docs/` | [Decisões de arquitetura](docs/adr/README.md), [limites conhecidos](docs/limites-conhecidos.md), [melhorias](docs/melhorias.md) e [permissões sugeridas](docs/permissoes-sugeridas.md) para os agentes |
| `rules/` e [`HARNESS.md`](HARNESS.md) | Regras e controles dos agentes de código |
| `.specs/` | [Requisitos](.specs/features/suporte-rag/spec.md), [design e contratos da API](.specs/features/suporte-rag/design.md) e [decisões](.specs/STATE.md) |

O projeto também serve para testar o desenvolvimento com agentes autônomos. O plano está em [`PLANO.md`](PLANO.md), e as regras dos agentes, em [`AGENTS.md`](AGENTS.md).
