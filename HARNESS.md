# Harness

O que orienta e o que confere o trabalho dos agentes neste repositório. Modelo da skill `harness-engineering`. Atualize ao criar ou remover um controle.

## 1. Harnessability

- **Stack:** Python 3.12 com FastAPI, Angular e scripts em Node e Bash. Tipos fortes dos dois lados: `mypy --strict` e TypeScript.
- **Fronteiras:** um módulo por responsabilidade em `backend/src/support_api/`, conferidas por teste.
- **Maior risco:** a qualidade das respostas depende de um modelo local, que varia. Nenhum teste do gate cobre isso; só o eval.

## 2. Controles por categoria

Guia age antes; sensor, depois. Comp. é computacional (determinístico); Inf. é inferencial (julgamento de agente).

### Manutenibilidade
| Controle | Direção | Execução | Onde roda | Sinal para o agente |
| --- | --- | --- | --- | --- |
| `AGENTS.md` e `rules/` | Guia | Inf. | Início da tarefa | Quick reference por tipo de tarefa |
| Ruff, ESLint e Prettier | Sensor | Comp. | Gate e CI | Arquivo, linha e regra |
| `mypy --strict` e build do Angular | Sensor | Comp. | Gate e CI | Arquivo, linha e tipo |
| Bandit e `pip-audit` | Sensor | Comp. | Gate e CI | Falha ou pacote vulnerável |
| `scripts/harness.mjs` | Sensor | Comp. | Gate e CI | O que está errado e como corrigir |
| Revisão do dev sênior, com os MCPs do `.mcp.json` | Sensor | Inf. | Antes do PR | Relatório com gravidade |

### Fitness de arquitetura
| Controle | Direção | Execução | Onde roda | Sinal para o agente |
| --- | --- | --- | --- | --- |
| `docs/adr/` e `.specs/STATE.md` | Guia | Inf. | Antes de decidir | Coluna "Leia antes de" |
| `backend/tests/test_architecture.py` | Sensor | Comp. | Gate e CI | Módulo, import proibido e a regra |
| Paridade entre o fake e o `ChatOllama` | Sensor | Comp. | Gate e CI | Sequência que divergiu |
| `scripts/contact.test.mjs`: tela igual à base | Sensor | Comp. | Gate e CI | Valor que divergiu |

### Comportamento
| Controle | Direção | Execução | Onde roda | Sinal para o agente |
| --- | --- | --- | --- | --- |
| `spec.md` e `tasks.md` | Guia | Inf. | Antes de codar | Critério com ID e `Done when` |
| Testes com fakes, 90% de cobertura no back-end | Sensor | Comp. | Gate e CI | Teste e valor esperado |
| `scripts/eval.mjs`, com o Ollama real | Sensor | Comp. | Manual | Pergunta que falhou e meta |
| Mutação em cópia | Sensor | Comp. | Manual, por tarefa | Mutante que sobreviveu |
| `.specs/LESSONS.md`, só as confirmadas | Guia | Inf. | Ao especificar | Regra e evidência |
| QA, QA-cliente e verificador | Sensor | Inf. | Por tarefa | Relatório e `validation.md` |

## 3. Modos de falha

| Falha | O que segura aqui |
| --- | --- |
| One-shot Hero | Uma tarefa por vez e um PR por tarefa; feature própria por melhoria |
| Vitória prematura | `Done when` por tarefa, status `Not Met` e a meta que não muda para passar (AD-019) |
| Amnésia entre sessões | `scripts/session-start.sh`, Handoff de até 15 linhas e limites conhecidos em arquivo próprio |
| "Pronto" sem teste real | `scripts/check.sh all` com saída 0 ou 1; eval com o modelo real |
| Processo único | Dev, QA, sênior e verificador em agentes separados (AD-003); só o dono faz merge |
| Slop acumulado | Fronteiras, tipos, limite de linhas e rastreabilidade no gate |

## 4. Eval gates e ciclo

1. **Ao editar:** o teste do módulo.
2. **Antes do PR:** `scripts/check.sh all`, cerca de 20 s. Saída diferente de 0 bloqueia; a saída do que falhou volta ao agente.
3. **No PR:** o CI roda `scripts/check.sh backend` e `frontend`. O `harness.mjs` vai no job do front, que tem o Node.
4. **Se a base, a busca ou o prompt mudar:** `node scripts/eval.mjs`, antes e depois.
5. **Parada:** 3 tentativas sem sucesso; depois, PR em rascunho com o bloqueio.

## 5. Lacunas

- O ruleset não exige os checks do CI (L22): o dono decide.
- O eval não roda no CI, porque precisa do Ollama, e confere um trecho em só parte das respostas (L14).
- Não há teste no navegador dentro do gate. O jsdom não move o foco com Tab nem abre a FAQ com Enter: a UI-11 depende do QA, à mão. Um navegador no gate pede dependência nova.
- As regras de recusa do prompt podem ser apagadas sem que o gate falhe; só o eval pegaria. A T18 fecha isso (L27).
- Mutação é manual, e nada confere se foi feita. Na última, 6 de 37 escaparam.
- Os validadores da skill `tlc-spec-driven` não rodam no CI. O `harness.mjs` cobre a rastreabilidade e as dependências, não o formato dos critérios.
- Nada confere a mensagem de commit nem a descrição do PR.
- `session-start.sh` não roda sozinho: ligá-lo a um hook muda `.claude/settings.json`, e isso é do dono (AD-011).
- Os bloqueios do `.claude/settings.json` comparam texto e têm [furos conhecidos](docs/permissoes-sugeridas.md#limite-dos-bloqueios).
- Só um agente por vez usa o Ollama, e quem garante é a combinação entre eles, não um sensor.

## 6. Steering log

Todos de 2026-12-27, da execução das tarefas T1 a T17.

| Problema | Controle criado |
| --- | --- |
| Teste de conexão que vazava travava a suíte em vez de falhar | Prazo no teste (`fa25d3e`) e regra em `rules/testes.md` |
| `exclude-newer` só com o dia valia no fuso de cada máquina, e o CI recusou o `uv.lock` | Data com horário em UTC (`d50ef22`) |
| Mutantes sobreviviam a suítes verdes: 3 de 21 na T7, 3 de 26 na T14 | Mutação como passo da tarefa, em `rules/testes.md` |
| "Resolvido" escrito com 18 de 24 cidades falhando (E45) | QA com frases próprias; regra "resultado parcial é parcial" |
| Descrição de PR vaga, apontada pelo dono | Modelo de PR e `rules/pull-request.md` |
| Handoff virou diário, com PRs fundidos descritos como abertos | Limite de linhas no `harness.mjs`; `session-start.sh` lê o Git |
| E-mail da tela podia divergir da base | `scripts/contact.test.mjs` |
| Setas do diagrama não batiam com `Depends on` em 5 pontos | Conferência no `harness.mjs` |
| A lista fixa de tarefas do `run-agent.sh` parou na T10 | O script lê os `tasks.md`, com teste |
| O `harness.mjs` recusava trabalho certo: dependência de outra feature, sigla no `Requirement`, tabela alinhada, nota fora do Git | Casos aceitos em `scripts/harness.test.mjs`, ao lado dos recusados |
| 3 tentativas de texto se esgotaram na T8, na T12 e na T16 | Limites conhecidos guardam o que já foi tentado |
