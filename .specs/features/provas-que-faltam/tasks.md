# Provas que faltam: tarefas

Implemente com a skill `tlc-spec-driven`, ativada pelo nome. Valem o `AGENTS.md` e o `rules/testes.md`.

**Spec**: `.specs/features/provas-que-faltam/spec.md`
**Status**: Especificada, não iniciada

## Test Coverage Matrix

| Code Layer | Required Test Type | Coverage Expectation | Location Pattern | Run Command |
| --- | --- | --- | --- | --- |
| Prompt | unit | Um caso por regra | `backend/tests/chat/test_prompt.py` | `uv run --directory backend pytest tests/chat` |
| Rotas do chat e de saúde | integration | Cada motivo do 503 e a queda depois da indexação | `backend/tests/chat/test_chat.py` | `uv run --directory backend pytest tests/chat` |
| Tela | unit | Elemento, `tabIndex` e contorno | `frontend/src/**/*.spec.ts` | `cd frontend && npm test -- --no-watch` |

## Gate Check Commands

| Gate Level | When to Use | Command |
| --- | --- | --- |
| Quick | Durante o trabalho | `scripts/check.sh backend` ou `scripts/check.sh frontend` |
| Full | Antes do PR | `scripts/check.sh all` |

## Execution Plan

Uma tarefa, um PR, um dev. Um commit para cada grupo: prompt, 503 e prontidão, teclado e foco.

```
T18
```

## Task Breakdown

### Phase 1: Provas

### T18: Provas que faltam

**What**: testes que falham quando as regras do prompt, o motivo do 503, a prontidão, o acesso pelo teclado ou o contorno do foco são apagados.
**Where**: `backend/tests/chat/` e `frontend/src/app/support/`; nenhum arquivo de produção
**Depends on**: None
**Requirement**: PROVA-01 a PROVA-08

**Done when**:

- [ ] Cada regra do prompt tem o próprio caso; `test_prompt.py` continua com as asserções atuais
- [ ] O 503 do chat é conferido com `ollama_unavailable`, `model_missing` e `indexing_failed`
- [ ] Depois da falha de embedding, `/health/ready` responde 200 no mesmo teste
- [ ] `summary` da FAQ e "Parar" têm `tabIndex` 0
- [ ] O contorno é conferido com as folhas de estilo reais, a global e as dos componentes, não com uma cópia no teste
- [ ] Os 6 mutantes (B07, B23, B24, B25, F08 e F09) são detectados em cópia, um por vez, com o resultado no PR
- [ ] O PR diz o que continua só com conferência manual
- [ ] Sem dependência nova; nenhum teste apagado, pulado ou enfraquecido
- [ ] Gate `full` passa

**Tests**: unit (prompt e tela) e integration (`/api/chat` e `/health/ready`)
**Gate**: full

## Diagram-Definition Cross-Check

| Task | Depends On | Diagrama | Situação |
| --- | --- | --- | --- |
| T18 | None | Início | Confere |

## Test Co-location Validation

| Task | Camada | Matriz exige | Tarefa declara | Situação |
| --- | --- | --- | --- | --- |
| T18 | Prompt, rotas e tela | unit, integration | unit e integration | OK |
