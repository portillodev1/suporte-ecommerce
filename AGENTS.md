# Regras para agentes

## NUNCA
- Nunca faça commit direto na `main`. Use a branch `agent/<id>-<resumo>`.
- Nunca use `push --force` nem reescreva histórico.
- **Não faça merge**: quem revisa e faz o merge é o dono do repositório.
- Não apague, pule ou enfraqueça um teste para fazer passar.
- Nenhum segredo no repositório.
- Nunca commite valores de variáveis de ambiente. O `.env` fica no `.gitignore`; o `.env.example` lista só os nomes, com valores vazios.
- Não instale ferramentas globais nem altere arquivos fora do repositório.

## SEMPRE

### Antes de codar
- Leia o `PLANO.md` e a tarefa inteira no `TAREFAS.md`.
- Faça uma tarefa por vez, sem ampliar o escopo. Ideias extras vão na descrição do PR.

### Entrega
- Commits pequenos, no padrão Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`).
- Abra um PR por tarefa. **Não faça merge**: quem revisa e faz o merge é o dono do repositório.
- Dependência nova precisa ser justificada no PR.

### Qualidade
- Toda mudança de comportamento vem com teste.
- Antes de abrir o PR, build, testes e lint precisam passar.
- Após 3 tentativas sem sucesso, pare e descreva o bloqueio no PR (rascunho).

### Descrição do PR
O que mudou, como foi testado (comandos e resultado), o que ficou de fora e o que merece atenção na revisão. O dono exige detalhe: cenários, números, quem testou e o que não foi testado.

## ESPERE O DONO
- Merge, regra nova da loja, meta do eval, permissões do agente, e criar issue, label ou ruleset no GitHub.
- Commit, push da branch da tarefa e PR já estão autorizados (AD-001). Não pare para pedir.

## Quick reference

Abra só o que a sua tarefa pede. Não leia a documentação inteira.

| Você vai | Abra |
| --- | --- |
| Começar ou retomar uma sessão | `scripts/session-start.sh`, depois `.specs/STATE.md` |
| Mudar código ou dependência | `rules/implementacao.md` |
| Escrever ou corrigir teste | `rules/testes.md` |
| Mudar documento da loja, prompt, busca, nota ou eval | `rules/base-e-rag.md` |
| Planejar melhoria, decidir algo ou registrar problema | `rules/specs-e-issues.md` |
| Fazer commit ou abrir PR | `rules/pull-request.md` |
| Mudar algo já decidido, ou entender o porquê | `docs/adr/README.md` |
| Ver o que falha, o que já foi tentado e o que espera o dono | `docs/limites-conhecidos.md` |
| Mudar script, CI, guia ou sensor | `HARNESS.md` |
| Rodar o projeto ou o eval | `README.md` |

Da feature `.specs/features/suporte-rag/`, que é longa, leia só o trecho:

| Você vai mexer em | Seções do `design.md` |
| --- | --- |
| Módulo do back-end | "Components", na parte do módulo, e "Armadilhas" |
| Rota, evento ou erro | "Contratos HTTP" |
| Tela | "Front-end (T7)" e "Contratos HTTP" |
| Variável de ambiente | "Configuração por ambiente" |
| Documento da loja | "Formato da base de conhecimento" e "Documentos e fatos canônicos" |
| Prompt ou eval | "Prompt" e "eval/perguntas.json" |

Da `spec.md`, leia os critérios que a tarefa cita.

## Fluxo

1. **Estado:** `scripts/session-start.sh` e `.specs/STATE.md`. Se o Handoff contradiz o Git, vale o Git.
2. **ADR:** confira se a mudança toca uma decisão.
3. **Issue:** procure o problema em `docs/limites-conhecidos.md` e nas issues.
4. **Spec:** critérios testáveis, em feature própria para melhoria nova (AD-025).
5. **Tarefa:** uma por vez, no worktree `.worktrees/<id>`. `scripts/run-agent.sh <id>` cria e inicia.
6. **Gate:** `scripts/check.sh all`.
7. **Verificador:** outro agente confere cada critério e escreve o `validation.md`. Quem implementa não valida (AD-003).
8. **PR:** pelo modelo, com a descrição detalhada.

## Skills

Ative pelo nome: `tlc-spec-driven` para especificar, implementar e validar; `harness-engineering` para guias e sensores. Onde uma skill divergir deste arquivo ou do `STATE.md`, valem estes.
