# LESSONS - auto-maintained by scripts/lessons.py

> Machine-owned. Do NOT hand-edit. Changes are overwritten on the next `lessons.py` write.
> Canonical state lives in `.specs/lessons.json`. Edit lessons only via the script.
> promote_threshold=2 distinct features · window_days=45 · quarantine_threshold=2

## Confirmed (load these at Specify/Design)

Corroborated across multiple features. Safe to apply as guidance.

_none_

## Candidates (under observation - do NOT load as guidance yet)

Seen once or not yet corroborated. Tracked, not trusted.

### L-001 - Regra de segurança que só existe no texto do prompt precisa de asserção sobre esse texto
- signal: `surviving_mutant` · recurrence: 1 feature(s) · scope: `prompt` · harmful: 0
- features: suporte-rag
- evidence: B24 e B25; backend/tests/chat/test_prompt.py:22 (prompt)
- last seen: 2026-12-27T21:31:09Z

### L-002 - Critério de tela sobre teclado e foco precisa de teste em navegador; o jsdom não o cobre
- signal: `surviving_mutant` · recurrence: 1 feature(s) · scope: `front-end` · harmful: 0
- features: suporte-rag
- evidence: F08 e F09; UI-11 (front-end)
- last seen: 2026-12-27T21:31:09Z

### L-003 - Critério de busca precisa citar o conjunto de frases que deve passar
- signal: `spec_precision_gap` · recurrence: 1 feature(s) · scope: `busca` · harmful: 0
- features: suporte-rag
- evidence: KB-07; eval/relatorio.md:114 (busca)
- last seen: 2026-12-27T21:31:09Z

### L-004 - Caso de borda com duas consequências precisa de asserção para as duas
- signal: `surviving_mutant` · recurrence: 1 feature(s) · scope: `back-end` · harmful: 0
- features: suporte-rag
- evidence: B23; backend/tests/chat/test_chat.py:223 (back-end)
- last seen: 2026-12-27T21:31:09Z

### L-005 - Teste de erro com motivo variável precisa de um valor diferente do inicial
- signal: `surviving_mutant` · recurrence: 1 feature(s) · scope: `back-end` · harmful: 0
- features: suporte-rag
- evidence: B07; backend/tests/chat/test_chat.py:214 (back-end)
- last seen: 2026-12-27T21:31:09Z

### L-006 - Lista fixa de tarefas em script envelhece quando o plano cresce
- signal: `ac_gap` · recurrence: 1 feature(s) · scope: `scripts` · harmful: 0
- features: suporte-rag
- evidence: OPS-03; scripts/run-agent.sh:19 na a0e61ef (scripts)
- last seen: 2026-12-27T21:31:09Z

## Quarantined (failed when applied - ignore)

A confirmed lesson that recurred alongside failure. Kept for the maintainer to review.

_none_
