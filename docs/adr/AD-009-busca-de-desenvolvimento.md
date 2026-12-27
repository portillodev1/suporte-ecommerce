# AD-009: Busca de desenvolvimento para calibrar a nota mínima

- **Status**: aceito
- **Data**: 2026-12-27
- **Decisores**: agente, em modo autônomo (AD-001)

## Contexto

O PLANO manda calibrar a nota mínima com o eval. Para isso, o script precisa das notas de todos os trechos, inclusive dos que ficariam abaixo da mínima, e o chat não as mostra.

## Decisão

`POST /api/dev/search` devolve os trechos mais próximos sem aplicar a nota mínima. Só existe com `SUPPORT_ENVIRONMENT=development`; em `production`, responde 404. O eval usa essa rota pela API real.

## Alternativas consideradas

- **Projeto extra só para calibrar:** é o que a decisão quis evitar.
- Outras: não registrado.

## Consequências

- **Positivas**: a medição usa o mesmo código da busca do chat, incluindo a reescrita desde a T9.
- **Negativas**: há uma rota a mais, e o ambiente padrão é `development`. O design aceita isso porque é uma demonstração local, e a busca só mostra conteúdo público.
- **A acompanhar**: publicar a aplicação exigiria `production`. Isso está fora do escopo do PLANO.

## Fontes

- RET-03 e RET-04 na [spec](../../.specs/features/suporte-rag/spec.md).
- [Contrato da rota](../../.specs/features/suporte-rag/design.md#post-apidevsearch-só-com-support_environmentdevelopment) e [Tech Decisions](../../.specs/features/suporte-rag/design.md#tech-decisions) no design.
