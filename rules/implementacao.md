# Implementação

Para quem muda código em `backend/`, `frontend/` ou `scripts/`. A regra vale para o que você muda, não para refazer o que já existe.

## Antes

- Leia o módulo, os testes dele e a seção dele no [design](../.specs/features/suporte-rag/design.md#components). Reaproveite o que existe antes de criar.
- Vai mudar algo decidido? Procure no [índice de ADRs](../docs/adr/README.md). Contrariar uma decisão exige outra, com número novo.
- Prefira a solução mais simples que cumpre o critério. Sem abstração para um uso só.

## Fronteiras do back-end

| Módulo | Pode importar |
| --- | --- |
| `settings` | nenhum outro |
| `ai` | `settings` |
| `context` | `ai`, `common`, `knowledge`, `settings` |
| `common` | `context` |
| `knowledge` | `context` |
| `indexing` | `common`, `context`, `knowledge` |
| `retrieval` | `common`, `context`, `knowledge` |
| `chat` | `common`, `context`, `retrieval`, `settings` |

- Exceção única: `retrieval.rewriter` importa `chat.history` (L24). Não crie outra.
- Só `ai/providers.py` importa `langchain_ollama`. O resto usa `BaseChatModel` e `Embeddings`.
- `backend/tests/test_architecture.py` falha se a fronteira for violada. Corrija o import, não o teste.

## Código

- Código, JSON e configuração em inglês; textos de tela, conteúdo e documentação em português (AD-005).
- Configuração nova: variável `SUPPORT_` em `settings.py`, com padrão e limites; nome sem valor no `.env.example`; linha na tabela do README e do design.
- Limite do histórico: fica no back-end e na tela (`frontend/src/app/support/chat-panel.ts`). Mudar só a variável não muda a conversa de quem usa a página.
- Nenhum texto da conversa no log nem em mensagem de erro (CHAT-17).
- Erro HTTP sai em `application/problem+json`, com `code`, pelo formato do [design](../.specs/features/suporte-rag/design.md#erros-http).
- Na tela, pergunta e resposta são texto simples. `innerHTML` não entra.
- Mudou contrato, configuração ou comportamento visível? README, spec e design mudam no mesmo PR.

## Dependências

- Dependência nova precisa ser justificada no PR e ganha ADR. Antes, confira se a biblioteca padrão ou uma já instalada resolve.
- `uv.lock` e `package-lock.json` vão no mesmo commit. A data de `exclude-newer` só avança com motivo no PR ([AD-016](../docs/adr/AD-016-corte-de-data-das-dependencias.md)).
- Na dúvida sobre uma API de biblioteca, leia o código instalado ou a documentação oficial. Não invente.

## Pronto quando

`scripts/check.sh all` termina com "Tudo certo", e a árvore está limpa.
