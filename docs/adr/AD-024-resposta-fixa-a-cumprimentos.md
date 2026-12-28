# AD-024: Resposta fixa a cumprimentos

- **Status**: aceito
- **Data**: 2026-12-27
- **Decisores**: dono, que aprovou o item M7 (AD-022); a regra é do agente, na T14

## Contexto

"obrigada!" recebia "Não encontrei essa informação", porque o cumprimento passava pela busca e pela LLM como se fosse uma pergunta.

## Decisão

Mensagem que é **inteira** formada por frases de uma lista fixa recebe uma de duas respostas prontas, sem reescrita, busca nem LLM. Com "?", só valem as cortesias, como "oi, tudo bem?". O cumprimento e a resposta dele saem do histórico das perguntas seguintes. O resultado é `answered` com `sources` vazio, exceção registrada na CHAT-02.

## Alternativas consideradas

Não registrado no repositório. O item aprovado já previa a resposta sem busca nem LLM.

## Consequências

- **Positivas**: resposta na hora e sem fonte sem relação. O contato da recusa não aparece.
- **Negativas**: a lista não cobre todo cumprimento; o que fica de fora segue o caminho normal. Pergunta sem "?" formada só por frases da lista, como "bom dia, até amanhã", recebe a resposta pronta.
- **A acompanhar**: "sim", "não" e "ok" sozinhos ficam de fora, porque podem responder a algo dito antes.

## Fontes

- CHAT-18 e casos de borda na [spec](../../.specs/features/suporte-rag/spec.md#edge-cases), e [chat no design](../../.specs/features/suporte-rag/design.md#chat-t6).
- [Melhorias](../melhorias.md), item 8, e commits `6d5e97b` e `473c2f3`.
