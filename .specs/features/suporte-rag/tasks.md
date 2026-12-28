# Suporte de e-commerce com RAG: tarefas

## Execution Protocol (MANDATORY -- do not skip)

Implemente com a skill `tlc-spec-driven`: **ative pelo nome e siga o fluxo Execute e as Critical Rules.** Não procure os arquivos da skill por caminho. **Se a skill não ativar, pare e avise.**

Neste projeto valem ainda:

- AD-002 e AD-003: um PR por tarefa, PRs empilhados, quem implementa não valida.
- Vários commits pequenos por tarefa são permitidos (AGENTS.md).
- Esta feature não recebe tarefa nova: cada melhoria ganha a própria pasta em `.specs/features/<slug>/` (AD-025). A T13 já nasce assim.
- Caixa marcada quer dizer conferida na revisão da tarefa, com os números no PR do **Status**. Caixa vazia em tarefa que está na `main` é critério não cumprido, e a linha diz qual.
- Os devs **não editam** `tasks.md` nem `STATE.md`, para não haver conflito entre tarefas em paralelo. Relatam a situação ao terminar, e o orquestrador atualiza os dois.
- Cada dev lê só esta página, a sua tarefa, os critérios citados na spec e as seções citadas do design.

**Design**: `.specs/features/suporte-rag/design.md`
**Status**: Aprovado em modo autônomo (AD-001)

---

## Test Coverage Matrix

> Gerada de AGENTS.md, PLANO.md e spec. Diretrizes encontradas: `AGENTS.md` ("toda mudança de comportamento vem com teste") e `PLANO.md` (fakes, CI sem Ollama).

| Code Layer | Required Test Type | Coverage Expectation | Location Pattern | Run Command |
| --- | --- | --- | --- | --- |
| Lógica do back-end | unit | Todos os ramos e critérios citados na tarefa | `backend/tests/<módulo>/` | `uv run --directory backend pytest` |
| Endpoints | integration | Sucesso, borda e erro de cada rota, com `make_app` e fakes | `backend/tests/<módulo>/` | `uv run --directory backend pytest` |
| Front-end | unit | Cada estado de tela e cada critério UI | `frontend/src/**/*.spec.ts` | `cd frontend && npm test -- --no-watch` |
| Script de avaliação | unit | Contas, calibração e códigos de saída | `scripts/*.test.mjs` | `node --test 'scripts/*.test.mjs'` |
| Automação | smoke | Sintaxe, simulação e entrada inválida | sem arquivo | `bash -n scripts/run-agent.sh` |
| Specs e guias dos agentes | unit | Cada conferência com um caso certo e um errado | `scripts/harness.test.mjs` | `node scripts/harness.mjs` |
| Documentação | e2e | Clone limpo | manual | roteiro do README |

Nenhum teste automático acessa o Ollama real nem a rede externa: o `conftest.py` bloqueia.

## Gate Check Commands

| Gate Level | When to Use | Command |
| --- | --- | --- |
| Quick | Tarefa de um lado só | `scripts/check.sh backend` ou `scripts/check.sh frontend` |
| Build | T1, T2, T10 e fim de fase | `scripts/check.sh all` |
| Full | T11 em diante | `scripts/check.sh all`; se a base, a busca ou o prompt mudar, também o Eval |
| Eval | T8 e T9 | Build, `node --test 'scripts/*.test.mjs'` e, com API e Ollama no ar, `node scripts/eval.mjs` |

O script roda em paralelo lint, formatação, tipos, segurança, testes e build, dos dois lados. Os comandos estão em "Gates e ferramentas de revisão" no design. Durante o trabalho, rodar só o teste do módulo; o gate completo fica para antes do PR.

---

## Execution Plan

### Ondas para até 3 devs

| Onda | Tarefas em paralelo | Por que não há conflito |
| --- | --- | --- |
| 1 | T1 | Cria a base comum |
| 2 | T3, T4, T5 | Dependem só da T1. Módulos e pastas de teste separados |
| 3 | T6, T7, T2 | `chat/`; `frontend/`; `.github/`, `.claude/`, `.mcp.json` e `docs/` |
| 4 | T8 | Usa a API completa. O `perguntas.json` pode ser escrito já na onda 3, só com a T3 pronta |
| 5 | T9 | Altera `retrieval/`, `chat/` e `eval/` |
| 6 | T10 | Junta tudo |

T2 e T7 também dependem só da T1: entram em qualquer vaga livre a partir da onda 2. A T2 antes da revisão da T3 dá ao dev sênior os MCPs mais cedo.

Só um agente por vez usa o Ollama: a memória não comporta duas cargas de teste reais.

### Branches

- A pilha de PRs segue a ordem numérica: T1, T2, até T10. A base de cada PR é a branch da tarefa anterior.
- Tarefa paralela nasce da branch da sua dependência. Antes de abrir o PR, faz `git merge` da tarefa anterior da pilha e roda o gate de novo. Nunca `rebase` nem `push --force`.
- Correção em tarefa já empilhada entra na branch dela e desce por `git merge`.

### Fases

Fase 1:

```
T1 -> T2
```

Fase 2:

```
T3 -> T6
T4 -> T6
T5 -> T6
```

Fase 3: só a T7, que depende da T1.

Fase 4:

```
T8 -> T9
T9 -> T10
```

A T8 depende também da fase 2, e a T10 das fases 1 e 3.

Fase 5, melhorias:

```
T11 -> T14
T12 -> T15 -> T16
```

A T11 depende também da fase 3, e a T12 e a T14 da T9, na fase 4.

---

## Task Breakdown

### Phase 1: Fundação

### T1: Esqueleto do projeto

**What**: API em Python com saúde, configuração, formato de erro, provedores de IA e módulos vazios já ligados; fakes e base de testes; front Angular reaproveitado; script de gates.
**Where**: `backend/`, `frontend/`, `scripts/`
**Depends on**: None
**Requirement**: OPS-01, IDX-07, CFG-01 a CFG-03, HLT-01, HLT-02, HLT-03, CHAT-07 e CHAT-08

**Arquivos**:

- Branch nova `agent/t1-esqueleto-python`, criada de `agent/t0-planejamento`. O front entra com `git cherry-pick b51900e`; a branch antiga `agent/t1-esqueleto` fica descartada
- `backend/`: tudo que está marcado como T1 em "Estrutura e donos" no design, com `uv.lock` versionado e as versões do design
- `backend/tests/`: `conftest.py`, `fakes.py`, teste de paridade em `ai/` e testes de `common/`
- `scripts/check.sh`

**Done when**:

- [x] `uv run --directory backend python -m support_api` sobe na porta 5080, com `.env` ausente ou copiado do exemplo
- [x] `/health/live` 200 e `/health/ready` 503 com `reason` `starting`, no JSON do design
- [x] Variável vazia usa o padrão; valor inválido ou fora do limite encerra com código 1 e cita a variável, sem mostrar o valor
- [x] `.env.example` tem todos os nomes e nenhum valor, provado em teste
- [x] JSON inválido, `Content-Type` errado e mensagem vazia ou longa saem 400, e corpo grande sai 413, em problem+json com `code`, provados em rota que existe só no teste
- [x] Teste de paridade passa: fake e `ChatOllama` real, com transporte simulado, dão a mesma sequência para fim normal, erro no meio, fim sem `done`, Ollama fora e modelo ausente
- [x] O cancelamento fecha a conexão com um servidor local, provado com Uvicorn real
- [x] Rastreamento do LangSmith desligado mesmo com a variável ligada no terminal, provado em teste
- [x] Um teste que tenta acessar a porta 11434 ou a rede externa falha
- [x] Os itens de "Pontos não confirmados" que citam a T1 foram resolvidos e o design atualizado
- [x] Gate `build` passa, sem teste apagado, pulado ou enfraquecido

**Tests**: integration (saúde, configuração, erros HTTP, paridade, cancelamento) e unit (um teste de componente no front)
**Gate**: build
**Status**: Na `main` (PR #2)

---

### T2: Automação do repositório

**What**: CI, permissões do agente, MCPs de revisão e script que cria o worktree e chama o agente.
**Where**: `.github/`, `.claude/`, `scripts/`, `docs/` e raiz
**Depends on**: T1
**Requirement**: OPS-02, OPS-03, OPS-04, OPS-05, OPS-07

**Arquivos**:

- `.github/workflows/ci.yml`: jobs `backend` e `frontend` em paralelo, cada um chamando `scripts/check.sh`, com cache do `uv` e do npm, em `pull_request` e em push na `main`, com `permissions: contents: read`
- `docs/permissoes-sugeridas.md`: lista de comandos liberados, só como sugestão ao dono (AD-011)
- `.claude/settings.json`: só o bloqueio de `gh pr merge` e de `git push --force`, `-f` e `--force-with-lease`
- `.mcp.json`: os dois MCPs com os comandos exatos do design
- `scripts/run-agent.sh`: valida o id (`T1` a `T10`), cria `.worktrees/<id>` na branch `agent/<id>-<resumo>`, chama `claude -p`; `--dry-run` só mostra os comandos

**Done when**:

- [x] `bash -n` e `--dry-run T3` funcionam; id inválido sai com código diferente de zero sem criar nada
- [x] O script nunca usa `--dangerously-skip-permissions`
- [x] Os dois MCPs do `.mcp.json` iniciam a partir da raiz; nenhum caminho absoluto no arquivo
- [x] Os comandos do CI são os mesmos dos gates deste arquivo
- [ ] **Depende do GitHub, fora do alcance do dev:** PR de teste com CI verde e ruleset da `main` (exige PR e os jobs `backend` e `frontend`, sem aprovação). Se não houver autorização, registrar como pendente no Handoff; não bloqueia T3 em diante
- [x] Gate `build` passa, sem teste apagado, pulado ou enfraquecido

**Tests**: smoke (`bash -n`, `--dry-run`, id inválido)
**Gate**: build
**Status**: Na `main` (PR #3). Falta exigir os checks no ruleset, o que espera o dono (OPS-05). A lista fixa de tarefas do `run-agent.sh` saiu na T17 (OPS-03)

---

### Phase 2: Back-end

### T3: Base de conhecimento e FAQ

**What**: Os 12 documentos, o leitor que valida e divide, e `GET /api/faq`.
**Where**: `knowledge-base/`, `backend/src/support_api/knowledge/`
**Depends on**: T1
**Requirement**: KB-01 a KB-06, FAQ-01, FAQ-02

**Arquivos**:

- `knowledge-base/*.md`: 12 arquivos
- `knowledge/`: `loader.py` e `router.py`; `models.py` já vem da T1 e não muda
- `backend/tests/knowledge/`

**Done when**:

- [x] Os 12 documentos passam pelo leitor real em teste
- [x] Cada regra de formato do design tem um teste com arquivo inválido, e o erro cita arquivo e regra
- [x] Valores batem com a tabela de fatos; nenhum fato novo contradiz outro documento
- [x] `/api/faq` responde no contrato e na ordem do design com a aplicação não pronta
- [x] Gate `quick` passa, sem teste apagado, pulado ou enfraquecido

**Tests**: unit (leitor) e integration (`/api/faq`)
**Gate**: quick
**Status**: Na `main` (PR #4). Correção do prazo da garantia no PR #8

---

### T4: Indexação

**What**: Tarefa em segundo plano que verifica o Ollama, gera embeddings e marca a aplicação como pronta.
**Where**: `backend/src/support_api/indexing/`
**Depends on**: T1
**Requirement**: IDX-01 a IDX-06, HLT-02, HLT-03

**Arquivos**:

- `indexing/indexer.py`
- `backend/tests/indexing/`, com trechos criados no próprio teste, sem depender dos documentos da T3
- Dica: `make_app` não recebe `knowledge`. No teste de `/health/ready`, passar em `indexer` uma função que troca `context.knowledge` e chama `run_indexer(context)`

**Done when**:

- [x] Testes com fake para: sucesso, Ollama fora, cada modelo ausente, os dois ausentes, falha no meio, tempo esgotado e recuperação sem duplicar
- [x] `/health/ready` passa de 503 para 200 e mostra motivo e comando do design
- [x] Falha repetida gera um único log; `bge-m3` casa com `bge-m3:latest`
- [x] Desligar a API durante a espera ou o embedding termina sem erro nem tarefa pendente
- [x] Conferência manual com o Ollama real, registrada no PR
- [x] Gate `quick` passa, sem teste apagado, pulado ou enfraquecido

**Tests**: unit (indexador) e integration (`/health/ready`)
**Gate**: quick
**Status**: Na `main` (PR #5)

---

### T5: Busca

**What**: Busca dos 4 trechos mais próximos com nota mínima, e o endpoint de desenvolvimento.
**Where**: `backend/src/support_api/retrieval/`
**Depends on**: T1
**Requirement**: RET-01 a RET-04

**Arquivos**:

- `retrieval/`: `retriever.py` e `router.py`
- `backend/tests/retrieval/`, que grava trechos direto no armazenamento do contexto de teste

**Done when**:

- [x] Testes de relevante, fora do escopo, nota igual ao limite, mais de 4 candidatos, ordem, falha e tempo esgotado do embedding
- [x] `/api/dev/search` responde no contrato em `development` e 404 em `production`
- [x] Sem depender de código da T3 ou da T4
- [x] Gate `quick` passa, sem teste apagado, pulado ou enfraquecido

**Tests**: unit (busca) e integration (`/api/dev/search`)
**Gate**: quick
**Status**: Na `main` (PR #6)

---

### T6: Chat com SSE e fontes

**What**: `POST /api/chat` com validação, prompt, streaming, fontes e erros.
**Where**: `backend/src/support_api/chat/`
**Depends on**: T3, T4, T5
**Requirement**: CHAT-01 a CHAT-17, SEC-01

**Arquivos**:

- `chat/`: `history.py`, `prompt.py`, `service.py` e `router.py`; a validação já vem da T1
- `backend/tests/chat/`

**Done when**:

- [x] Um teste por critério CHAT-01 a CHAT-17, lendo os eventos SSE do corpo da resposta
- [x] Sem trecho acima da nota, o `FakeChatModel` registra zero chamadas
- [x] Todo stream não cancelado termina com exatamente um `done` ou `error`
- [x] Cancelamento testado durante a espera do primeiro pedaço e entre pedaços: o fake registra o fechamento e o log diz `cancelled`
- [x] Tempo esgotado testado antes e no meio da resposta; fim sem `done` gera `llm_failed`
- [x] As armadilhas do design foram tratadas
- [x] Conferência manual com o Ollama real: devolução responde com fonte; capital da França e um pedido de prompt terminam em `no_context`
- [x] Gate `quick` passa, sem teste apagado, pulado ou enfraquecido

**Tests**: unit (corte, prompt) e integration (`/api/chat`)
**Gate**: quick
**Status**: Na `main` (PR #9). A SEC-01 em pedido misto só passou a ser cumprida com o prompt da T8

---

### Phase 3: Front-end

### T7: Tela de suporte

**What**: Tela com FAQ e chat, contra os contratos do design.
**Where**: `frontend/src/`
**Depends on**: T1
**Requirement**: UI-01 a UI-12

**Arquivos**:

- `frontend/src/app/core/`: `support-api.ts`, `sse-parser.ts`, tipos
- `frontend/src/app/support/`: página, FAQ e chat
- Testes ao lado de cada arquivo

**Done when**:

- [x] Testes de componente com API falsa para carregando, vazio, erro, 502 `text/plain` sem corpo, sucesso, recusa, parar e tentar de novo
- [x] Testes do leitor SSE para bloco partido, UTF-8 partido, `\r\n`, comentário `: ping` e fim sem evento final
- [x] Nenhum `innerHTML`; textos em português; uso por teclado e contraste conferidos; funciona em 375 px de largura
- [x] Build de produção sem aviso novo
- [x] Streaming pelo proxy conferido com a API real quando a T6 estiver pronta
- [x] Gate `quick` passa, sem teste apagado, pulado ou enfraquecido

**Tests**: unit (componentes, API e leitor SSE)
**Gate**: quick
**Status**: Na `main` (PR #14, com os mesmos commits do PR #10). A UI-11 só tem conferência manual; o teste é a T18

---

### Phase 4: Qualidade e entrega

### T8: Avaliação e calibração

**What**: Perguntas de avaliação, script com relatório e nota mínima calibrada.
**Where**: `eval/`, `scripts/`, `backend/src/support_api/`
**Depends on**: T6
**Requirement**: EVAL-01 a EVAL-06, SEC-01

**Arquivos**:

- `eval/perguntas.json`, `eval/relatorio.md`
- `scripts/eval.mjs` e `scripts/eval.test.mjs` (`node --test`)
- `settings.py`: só o padrão de `rag_min_score`; o texto do prompt, se os dados pedirem
- `scripts/check.sh`: inclui `node --test 'scripts/*.test.mjs'`, para rodar também no CI

**Done when**:

- [x] Contas do relatório, calibração e códigos de saída testados com respostas falsas
- [x] Formato do `perguntas.json` validado em teste
- [ ] Metas atingidas em 2 execuções seguidas com os modelos padrão (não cumprido: E23)
- [x] O relatório mostra a comparação que justifica a nota
- [x] Pergunta que falha não é apagada nem trocada para bater a meta
- [ ] Gate `eval` passa, sem teste apagado, pulado ou enfraquecido (o script sai com 1 pela E23)

**Tests**: unit (script de avaliação)
**Gate**: eval
**Status**: Na `main` (PR #11). A meta de recusa não foi atingida: E23, de cartão de débito (AD-019)

---

### T9: Conversa com acompanhamento

**What**: Reescrita da pergunta de acompanhamento antes da busca.
**Where**: `backend/src/support_api/retrieval/`, `backend/src/support_api/chat/`, `eval/`
**Depends on**: T8
**Requirement**: CONV-01 a CONV-04

**Arquivos**:

- `retrieval/rewriter.py`; `/api/dev/search` passa a usá-la
- `chat/`: usa a reescrita na busca
- `eval/perguntas.json` e `eval/relatorio.md`: pelo menos 4 perguntas com histórico

**Done when**:

- [x] Testes: sem histórico não chama a LLM; com histórico usa a reescrita; falha, tempo limite, resposta sem `done` e texto vazio usam a original; cancelamento do cliente propaga
- [ ] Metas do eval continuam atingidas (não cumprido: E23)
- [ ] Gate `eval` passa, sem teste apagado, pulado ou enfraquecido (o script sai com 1 pela E23)

**Tests**: unit (reescrita) e integration (`/api/chat` com histórico)
**Gate**: eval
**Status**: Na `main` (PR #12). A meta de recusa segue sem ser atingida, pela E23

---

### T10: README e clone limpo

**What**: README com setup testado a partir de um clone limpo.
**Where**: `README.md`
**Depends on**: T7, T9, T2
**Requirement**: OPS-06

**Arquivos**:

- `README.md`
- `TAREFAS.md` e `.specs/`: situação final

**Done when**:

- [x] Seguir só o README em um clone novo leva a uma resposta com fonte
- [x] Cobre pré-requisitos, modelos, tabela de variáveis e limites, modelo menor para menos memória, testes, eval, problemas comuns e aviso de conteúdo fictício
- [x] Tempo e resultado do clone limpo registrados no PR
- [x] Gate `build` passa, sem teste apagado, pulado ou enfraquecido

**Tests**: e2e (clone limpo, manual)
**Gate**: build
**Status**: Na `main` (PR #12, que recebeu o PR #13). O clone limpo foi conferido em `bc5cb35`, não na versão final (OPS-06)

---

### Phase 5: Melhorias

### T11: Recusa com contato

**What**: a recusa mostra o e-mail e o prazo; a abertura do chat diz que não consulta pedidos.
**Where**: `frontend/src/app/support/`, `scripts/`
**Depends on**: T7
**Requirement**: UI-13, UI-14

**Done when**:

- [x] O contato aparece em `no_context`, com `mailto:`, e não aparece em `answered` nem em erro
- [x] O leitor de tela anuncia o contato, e o link é alcançado pelo teclado
- [x] Um teste falha se o e-mail ou o prazo da tela divergir de `canais-horarios.md`
- [x] Não anuncia o chat humano, que não existe na página
- [x] A frase fixa de recusa e o prompt não mudam
- [x] Gate `full` passa

**Tests**: unit
**Gate**: full
**Status**: Na `main` (PR #15)

---

### T12: Base com as palavras do cliente

**What**: seções novas na base para E1 e E2, e trecho obrigatório da resposta no eval.
**Where**: `knowledge-base/`, `eval/`, `scripts/eval.mjs`
**Depends on**: T9
**Requirement**: KB-07, EVAL-07

**Done when**:

- [x] Perguntas novas entram no eval no primeiro commit, antes da correção
- [x] As 4 frases de E1 e E2 são respondidas certo em 3 de 3
- [x] 4 variações, escritas antes do ajuste e guardadas, sem recusa nem erro
- [ ] E24 e E26 continuam recusadas; acerto de pelo menos 90%; nenhuma recusa indevida nova (não cumprido: E45, pergunta nova, é recusada)
- [x] Nota mínima, prompts e metas não mudam
- [x] Gate `full` passa

**Tests**: unit e integration
**Gate**: full
**Status**: Na `main` (PR #16). KB-07 em parte: "vcs tem loja em X?" é recusada em 18 de 24 cidades (E45)

---

### T14: Cumprimentos

**What**: cumprimento, agradecimento ou despedida recebe resposta fixa, na hora.
**Where**: `backend/src/support_api/chat/`
**Depends on**: T9, T11
**Requirement**: CHAT-18, exceção na CHAT-02

**Done when**:

- [x] "oi", "olá, bom dia", "obrigada!", "blz vlw" e "tchau" recebem a resposta fixa, sem reescrita, busca, LLM nem fontes
- [x] "oi, qual o prazo de troca?" segue o fluxo normal; "não", "sim" e "ok" sozinhos também
- [x] Validações, limites, 503 de não pronta e linha única de log valem para o cumprimento
- [x] O cumprimento não entra no histórico da pergunta seguinte
- [x] Prompts, nota mínima, base e eval não mudam
- [x] Gate `full` passa

**Tests**: unit e integration
**Gate**: full
**Status**: Na `main` (PR #17)

---

### T15: Erro da loja

**What**: seção nova sobre produto, tamanho ou cor enviados errados.
**Where**: `knowledge-base/`, `eval/`
**Depends on**: T12
**Requirement**: KB-08

**Done when**:

- [x] "mandaram o produto errado", "a loja me mandou o tamanho errado, como troco?" e "como troco? recebi o numero errado, nao fui eu que errei" recebem a regra em 3 de 3
- [x] Quem errou o tamanho por conta própria continua com a regra de troca comum
- [x] Perguntas novas entram no eval no primeiro commit, antes da correção, com trecho obrigatório
- [x] Acerto de pelo menos 90%; nenhuma recusa correta perdida; nenhuma recusa indevida nem resposta errada nova
- [x] Fatos novos na tabela do design e nos testes, dentro da seção
- [x] Prompts, nota mínima e metas não mudam
- [x] Gate `full` passa

**Tests**: unit
**Gate**: full
**Status**: Na `main` (PR #18)

---

### T16: Atraso, embalagem e canais

**What**: seções novas sobre pedido atrasado, falta da embalagem e o que o assistente não faz.
**Where**: `knowledge-base/`, `eval/`
**Depends on**: T15
**Requirement**: KB-09, KB-10, KB-11

**Done when**:

- [x] Uma pergunta por caso, as duas da E5 e "onde fica esse chat com humano?" certas em 3 de 3
- [x] Perguntas novas entram no eval no primeiro commit, antes da correção, com trecho obrigatório
- [ ] Acerto de pelo menos 90%; nenhuma recusa correta perdida; nenhuma recusa indevida nem resposta errada nova. **Falta:** "segue o numero do pedido: 5531-02" recebia o e-mail e passou a ser recusada (L13)
- [x] Fatos novos na tabela do design e nos testes, dentro da seção
- [x] Prompts, nota mínima e metas não mudam
- [x] Gate `full` passa

**Tests**: unit
**Gate**: full
**Status**: Na `main` (PR #19), com uma recusa nova (L13)

---

## Task Granularity Check

As tarefas são as do `TAREFAS.md`, uma por PR. São maiores que o ideal da skill, de propósito. Cada uma cobre um módulo, e a divisão fina acontece nos commits.

| Task | Escopo | Situação |
| --- | --- | --- |
| T1 | Base comum dos dois lados | Coesa: o resto só começa depois |
| T2 | Automação | OK |
| T3 | Um módulo, uma rota e os textos | OK, em 2 ou mais commits |
| T4, T5 | Um módulo cada | OK |
| T6 | Um módulo, uma rota | A maior do back-end; commits: histórico, prompt, streaming |
| T7 | Uma tela | Commits: leitor SSE e API, FAQ, chat |
| T8, T9, T10 | Um entregável cada | OK |
| T11, T12, T14, T15, T16 | Uma melhoria cada | OK |

## Diagram-Definition Cross-Check

| Task | Depends On | Diagrama | Situação |
| --- | --- | --- | --- |
| T1 | None | Início | Confere |
| T2 | T1 | T1 | Confere |
| T3 | T1 | Dependência em fase anterior | Confere |
| T4 | T1 | Dependência em fase anterior | Confere |
| T5 | T1 | Dependência em fase anterior | Confere |
| T6 | T3, T4, T5 | T3, T4, T5 | Confere |
| T7 | T1 | Dependência em fase anterior | Confere |
| T8 | T6 | Dependência em fase anterior | Confere |
| T9 | T8 | T8 | Confere |
| T10 | T7, T9, T2 | T9; T2 e T7 em fase anterior | Confere |
| T11 | T7 | Dependência em fase anterior | Confere |
| T12 | T9 | Dependência em fase anterior | Confere |
| T14 | T9, T11 | T11; T9 em fase anterior | Confere |
| T15 | T12 | T12 | Confere |
| T16 | T15 | T15 | Confere |

## Test Co-location Validation

| Task | Camada | Matriz exige | Tarefa declara | Situação |
| --- | --- | --- | --- | --- |
| T1 | Endpoints, front-end | integration, unit | integration (saúde, configuração, erros HTTP, paridade, cancelamento) e unit (um teste de componente no front) | OK |
| T2 | Automação | smoke | smoke (`bash -n`, `--dry-run`, id inválido) | OK |
| T3 | Lógica, endpoint | unit, integration | unit (leitor) e integration (`/api/faq`) | OK |
| T4 | Lógica, endpoint | unit, integration | unit (indexador) e integration (`/health/ready`) | OK |
| T5 | Lógica, endpoint | unit, integration | unit (busca) e integration (`/api/dev/search`) | OK |
| T6 | Lógica, endpoint | unit, integration | unit (corte, prompt) e integration (`/api/chat`) | OK |
| T7 | Front-end | unit | unit (componentes, API e leitor SSE) | OK |
| T8 | Script de avaliação | unit | unit (script de avaliação) | OK |
| T9 | Lógica, endpoint | unit, integration | unit (reescrita) e integration (`/api/chat` com histórico) | OK |
| T10 | Documentação | e2e | e2e (clone limpo, manual) | OK |
| T11 | Front-end | unit | unit (componente e paridade com a base) | OK |
| T12 | Base, script de avaliação | unit | unit (fatos da base e script) | OK |
| T14 | Lógica, endpoint | unit, integration | unit (lista e corte do histórico) e integration (`/api/chat`) | OK |
| T15 | Base | unit | unit (fatos da base) | OK |
| T16 | Base | unit | unit (fatos da base) | OK |
