# AD-020: Pergunta reescrita só na busca

- **Status**: aceito
- **Data**: 2026-12-27
- **Decisores**: agente, em modo autônomo (AD-001), na T9

## Contexto

Uma continuação como "e se for presente?" não tem assunto suficiente para a busca. A T9 pede reescrever a pergunta com o histórico.

## Decisão

Com histórico, uma chamada extra à LLM reescreve a pergunta, e só a busca usa o resultado. A LLM de resposta recebe a pergunta original e o histórico. Se a reescrita falha, demora ou volta vazia ou cortada, vale a pergunta original.

## Alternativas consideradas

Não registrado.

## Consequências

- **Positivas**: erro na reescrita atinge só a busca, e o cliente ainda recebe resposta quando ela falha.
- **Negativas**: cada continuação espera uma chamada a mais. Quando a reescrita perde o assunto, a busca traz documentos de outro tema (casos E3 e E4 de `docs/melhorias.md`).
- **A acompanhar**: a T13 trata da reescrita que perde o assunto.

## Fontes

- CONV-01 a CONV-03 na [spec](../../.specs/features/suporte-rag/spec.md) e [rewriter no design](../../.specs/features/suporte-rag/design.md#rewriter-t9).
- [Melhorias](../melhorias.md) e commit `775de88`.
