# AD-018: Nota mínima de 0,43

- **Status**: aceito
- **Data**: 2026-12-27
- **Decisores**: agente, em modo autônomo (AD-001), na T8

## Contexto

A nota mínima decide quais trechos chegam à LLM. O valor de 0,45 era provisório, de uma sondagem com 3 trechos. O PLANO manda calibrar com o eval. Nenhuma nota separa todas as perguntas do escopo das de fora.

## Decisão

O padrão de `SUPPORT_RAG_MIN_SCORE` é 0,43. Regra: entre as notas com pelo menos 95% de acerto, vale a que mais recusa; no empate, a de maior acerto e depois a maior. A LLM cobre as recusas que a nota não pega.

## Alternativas consideradas

- **0,46:** saía da regra original, "a maior nota com 95% de acerto". Na T8, de 0,43 a 0,46 a recusa pela nota era a mesma (46,2%), mas o acerto caía de 100% para 95,5%.
- **Baixar a nota:** cortado em `docs/melhorias.md`, porque perguntas hoje barradas passariam a depender da LLM.

## Consequências

- **Positivas**: na T8, manteve todos os documentos esperados.
- **Negativas**: a regra mudou **depois** de ver os dados. O valor não tem folga: fica no limite da E12. Na medição da T15, o acerto é de 97,1%, com falha na E45, e a nota sozinha recusa 40%.
- **A acompanhar**: trocar o modelo de embedding ou editar a base exige medir de novo.

## Fontes

- [Calibração no design](../../.specs/features/suporte-rag/design.md#evalperguntasjson) e EVAL-03 a EVAL-05 na [spec](../../.specs/features/suporte-rag/spec.md).
- [Relatório do eval](../../eval/relatorio.md) e commit `fa68b19`.
