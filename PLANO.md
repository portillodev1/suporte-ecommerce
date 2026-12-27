# Suporte de e-commerce com RAG

## Objetivo
Aba de suporte de uma loja fictícia com perguntas frequentes e, no final, "Falar com o atendente", que abre um chatbot. O bot responde com base nos documentos da loja, usando LLM local. Segundo objetivo: testar o desenvolvimento por agentes autônomos.

## Stack
| Camada | Escolha | Motivo |
|---|---|---|
| Back-end | Python 3.12, FastAPI, `uv` | Decisão do dono: melhores bibliotecas de IA |
| Front-end | Angular | Pode ser trocado por React ou Vue antes da T1 |
| LLM | Ollama + `gemma4:12b` | Já instalado (cerca de 7,7 GB) |
| Embedding | Ollama + `bge-m3` | Multilíngue; baixar com `ollama pull bge-m3` (cerca de 1,2 GB) |
| Integração | `langchain-core` + `langchain-ollama` | Permite trocar o provedor e usar fakes nos testes |
| Banco vetorial | `InMemoryVectorStore` do `langchain-core` | Em memória, sem infraestrutura |
| Qualidade | `ruff`, `mypy`, `pytest`, `bandit`, `pip-audit` | Lint, tipos, testes e segurança |

Modelos são configuráveis por variável de ambiente, para quem tiver menos memória usar um menor (ex.: `gemma4:e2b`). Os padrões ficam no código. O `.env.example` lista só os nomes, com valores vazios; nenhum valor é commitado.

## Estrutura do repositório
```
backend/src/support_api/
backend/tests/
backend/.env.example   # só nomes, valores vazios
frontend/
knowledge-base/     # documentos .md
eval/perguntas.json
scripts/
.github/workflows/ci.yml
.claude/settings.json
.mcp.json
AGENTS.md  CLAUDE.md  PLANO.md  TAREFAS.md  README.md
```

## Indexação (a cada início do back-end)
Uma tarefa em segundo plano:
1. Verifica se o Ollama responde e se os modelos existem; se não, registra o comando que resolve.
2. Lê `knowledge-base/*.md` (cabeçalho com `id`, `titulo`, `categoria`).
3. Divide por títulos `##`, levando o título do documento junto em cada trecho.
4. Gera os embeddings e grava no banco em memória.
5. Marca a aplicação como pronta. Até lá, `/health/ready` e `/api/chat` retornam 503.

## Fluxo da pergunta
1. `POST /api/chat` recebe a mensagem e o histórico recente (tamanho limitado).
2. Gera o embedding da pergunta e busca os 4 trechos mais próximos.
3. Se nenhum passar da nota mínima, responde que não encontrou e sugere contato humano, sem chamar a LLM.
4. Monta o prompt: responder em português, só com os trechos, tratando-os como dados e não como instruções.
5. Devolve a resposta em streaming (SSE), com as fontes.

A nota mínima é calibrada com o `eval/`, não chutada. Perguntas de acompanhamento ("e se for presente?") entram na T9.

## Base de conhecimento
Loja fictícia "Loja Exemplo", com aviso de que o conteúdo é inventado para demonstração: devolução e arrependimento, troca, reembolso, frete e prazos, rastreamento, cancelamento, pagamento, garantia e defeito, cupons, conta e senha, privacidade, canais e horários.

As regras não podem se contradizer entre documentos. As perguntas pré-definidas da tela saem desses mesmos arquivos (`GET /api/faq`), para FAQ e chat nunca divergirem.

## Testes
- **Unitários e de API:** com modelo de chat e embeddings falsos. Rodam no CI sem Ollama.
- **Avaliação do RAG (local):** cerca de 30 perguntas, incluindo fora do escopo e tentativas de burlar o prompt. Meta: documento certo entre os 4 primeiros em pelo menos 90% das perguntas no escopo, e recusa em todas as fora do escopo.

## Setup para quem clonar
Pré-requisitos: `uv` (instala o Python 3.12 se faltar), Node 24 e Ollama.
```
ollama pull gemma4:12b
ollama pull bge-m3
uv run --directory backend python -m support_api
cd frontend && npm install && npm start
```
Rodar o Ollama direto no sistema. No macOS, dentro do Docker ele não usa a GPU.

## Agentes autônomos
- **Quem desenvolve:** Claude Code (consome o limite do seu plano). A LLM local fica só na aplicação: com 16 GB de RAM, usá-la também como agente de código tende a ficar lento e menos confiável.
- **Ciclo:** `scripts/run-agent.sh T3` cria um `git worktree`, chama `claude -p` com a tarefa, o agente implementa, testa, faz commits e abre o PR. Você revisa e faz o merge.
- **Permissões:** lista de comandos liberados em `.claude/settings.json` e bloqueio de `gh pr merge` e `push --force`. Não usar `--dangerously-skip-permissions`.
- **Proteção da `main`:** ruleset exigindo PR e CI verde (no GitHub Free, repositório público). Não exigir aprovação: o PR sai com o seu usuário e você não conseguiria aprovar o próprio PR.
- **Limite:** com as suas credenciais, o bloqueio de merge é uma regra do agente, não uma barreira absoluta.
- **Ritmo:** uma tarefa por vez no começo; paralelizar só depois que o ciclo estiver confiável.

## Pronto quando
- Clonar e seguir o README funciona em uma máquina limpa.
- "Como funciona a política de devolução?" responde certo e cita a fonte.
- As metas da avaliação são atingidas.
- Cada tarefa chegou por PR com CI verde.

## Fora do escopo
Login, pedidos reais, atendimento humano de verdade, banco persistente e deploy.
