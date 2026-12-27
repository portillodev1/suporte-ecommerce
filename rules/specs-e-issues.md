# Specs, decisões e issues

Para quem planeja uma mudança ou registra um problema. O formato vem da skill `tlc-spec-driven`: ative pelo nome.

## Onde cada coisa fica

| O quê | Onde |
| --- | --- |
| Problema ou ideia, ainda sem plano | [limites conhecidos](../docs/limites-conhecidos.md) e, quando o dono autorizar, uma issue |
| Requisitos, com ID e no formato "WHEN ... THEN ... SHALL" | `spec.md` da feature |
| Arquitetura, só quando há escolha a fazer | `design.md` da feature |
| Passos, dependências, testes e gate | `tasks.md` da feature |
| Prova de cada critério, escrita por quem não implementou; ninguém mais muda o veredito | `validation.md` da feature |
| Decisão que vale para o projeto | `.specs/STATE.md`; se for de arquitetura ou dependência, também um [ADR](../docs/adr/README.md) |
| Lista e situação das tarefas | `TAREFAS.md` |

## Regras

- **Melhoria nova ganha feature própria** em `.specs/features/<slug>/`. A `suporte-rag` está fechada para tarefas novas (AD-025).
- O tamanho define os arquivos: correção de até 3 arquivos dispensa design e tasks. Não crie arquivo vazio.
- Números não se repetem: o ID da tarefa (`T18`) é único no projeto, e o da decisão (`AD-027`) é o próximo livre.
- Cada critério tem uma linha na tabela de rastreabilidade, com a tarefa. A tarefa cita o critério de volta.
- Cada tarefa tem `Depends on`, `Requirement`, `Done when`, `Tests` e `Gate`. Dependência na mesma fase aparece como seta no diagrama; a de outra feature só precisa existir.
- Tarefa entregue: caixa marcada no `TAREFAS.md` e, no `tasks.md`, ``**Status**: Na `main` (PR #12)``, com as crases.
- O que falhou é `Not Met (motivo)`; o que ninguém provou é `Not Proven (motivo)`. Não marque como `Verified` sem prova.
- Documento novo tem até 100 linhas. Passou disso, divida e ligue.
- Com devs em paralelo, `tasks.md`, `TAREFAS.md` e `STATE.md` só são editados por quem coordena. O dev relata a situação ao terminar.
- O Handoff do `STATE.md` é uma foto: substitua a anterior, em até 15 linhas. Limite conhecido vai para `docs/limites-conhecidos.md`.

## Issues

- Uma issue por problema, com o modelo de `.github/ISSUE_TEMPLATE`: o que acontece, o esperado, como repetir, a evidência e o critério de aceite.
- Procure antes se já existe, aberta ou fechada.
- **Criar issue, label ou regra no GitHub espera a autorização do dono.** Até lá, escreva em limites conhecidos.
- O PR que resolve cita a issue com `Closes #n`.

## Conferência

- `node scripts/harness.mjs` confere ligações, limites de linhas, ADRs, dependências e rastreabilidade. Roda no gate e no CI.
- Antes de executar um plano, rode também `validate_spec.py` e `validate_tasks.py`, da skill. Antes de dar a feature por pronta, `validate_state.py`.
