# AD-012: Back-end em Python

- **Status**: aceito
- **Data**: 2026-12-27
- **Decisores**: dono do repositório

## Contexto

O PLANO original previa .NET 10 com Minimal API, porque o SDK já estava instalado, mais `Microsoft.Extensions.AI` e `OllamaSharp`. O planejamento foi refeito antes do merge da T1.

## Decisão

O back-end usa Python 3.12, FastAPI e `uv`. O motivo registrado no PLANO é ter as melhores bibliotecas de IA. Substitui o .NET e a AD-008.

## Alternativas consideradas

- **.NET 10, Minimal API:** era o plano original, trocado por decisão do dono. O esqueleto em .NET, na branch `agent/t1-esqueleto`, foi descartado.
- Outras linguagens: não registrado.

## Consequências

- **Positivas**: interfaces prontas para IA, com fakes nos testes (AD-015), e SSE nativo do FastAPI.
- **Negativas**: o esqueleto em .NET foi perdido, e o design e as tarefas do back-end foram reescritos.
- **A acompanhar**: o front Angular não mudou e foi reaproveitado.

## Fontes

- [PLANO](../../PLANO.md#stack), seção Stack. A versão em .NET está no commit `71b7acb`, e a troca, no `c52e8d9`.
- [Versões no design](../../.specs/features/suporte-rag/design.md#versões-verificadas-em-2026-12-27).
