# AD-007: Recusa com frase fixa e resultado `no_context`

- **Status**: aceito
- **Data**: 2026-12-27
- **Decisores**: agente, em modo autônomo (AD-001). A spec marca a escolha como não confirmada pelo dono

## Contexto

O PLANO pede recusa em todas as perguntas fora do escopo. A recusa pode nascer em dois lugares: na nota mínima, sem chamar a LLM, ou na própria LLM. Sem um sinal único, o eval não consegue medir a recusa.

## Decisão

Existe uma única frase de recusa, constante no back-end. Abaixo da nota mínima, o servidor a envia direto. Quando a LLM recusa, o servidor compara o começo do texto com `Não encontrei essa informação`. Nos dois casos, o evento final é `done` com `no_context` e `sources` vazio.

## Alternativas consideradas

Não registrado.

## Consequências

- **Positivas**: a recusa é mensurável, e a tela pode reagir a ela, como faz com o contato da T11.
- **Negativas**: a detecção depende de a LLM repetir o começo da frase. Recusa escrita de outro jeito, ou colada no fim de uma resposta, conta como `answered`.
- **A acompanhar**: mudar a frase exige conferir o prompt, a detecção e o eval juntos.

## Fontes

- CHAT-03, CHAT-04 e EVAL-05 na [spec](../../.specs/features/suporte-rag/spec.md).
- [Eventos SSE](../../.specs/features/suporte-rag/design.md#eventos-sse-de-apichat--200-textevent-stream), [Prompt](../../.specs/features/suporte-rag/design.md#prompt) e [riscos](../../.specs/features/suporte-rag/design.md#risks--concerns) no design.
