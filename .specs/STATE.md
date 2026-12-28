# STATE

Memória do projeto. Toda sessão nova lê este arquivo primeiro. O contexto e as alternativas das decisões de arquitetura estão nos ADRs: aqui só há a ligação. Campo "não registrado" quer dizer que ninguém anotou na época.

## Decisions

### AD-001
- **Decision**: O dono autorizou codar, testar e commitar sem confirmação. O merge dos PRs é só dele.
- **Reason**: não registrado
- **Trade-off**: não registrado
- **Scope**: todo o projeto
- **Date**: 2026-12-27
- **Status**: active

### AD-002
- **Decision**: Cada tarefa parte da branch da anterior (PRs empilhados), um PR por tarefa. Feedback do dono em PR vira tarefa separada.
- **Reason**: o trabalho não espera merge
- **Trade-off**: cada merge do dono pede integrar a `main` nas branches seguintes
- **Scope**: branches e PRs
- **Date**: 2026-12-27
- **Status**: active

### AD-003
- **Decision**: Papéis em subagents separados: PM, devs (até 3), QA, dev sênior (revisão antes do PR) e QA-cliente (etapa final).
- **Reason**: quem implementa não valida
- **Trade-off**: não registrado
- **Scope**: execução das tarefas
- **Date**: 2026-12-27
- **Status**: active

### AD-004
- **Decision**: Front-end em Angular.
- **Reason**: é a escolha padrão do PLANO.md
- **Trade-off**: React e Vue, que o PLANO permitia antes da T1, ficaram de fora
- **Scope**: `frontend/`
- **Date**: 2026-12-27
- **Status**: active

### AD-005
- **Decision**: Código, JSON da API e chaves de configuração em inglês. Conteúdo, cabeçalho dos documentos, textos de tela e documentação em português.
- **Reason**: não registrado
- **Trade-off**: não registrado
- **Scope**: todo o repositório
- **Date**: 2026-12-27
- **Status**: active

### AD-006
- **Decision**: A base é validada antes de a API subir, a FAQ funciona sem Ollama, e o indexador tenta de novo a cada 10 s.
- **Reason**: ver o ADR
- **Trade-off**: ver o ADR
- **Scope**: `knowledge/`, `indexing/`, `common/`
- **Date**: 2026-12-27
- **Status**: active
- **ADR**: [docs/adr/AD-006-faq-sem-ollama.md](../docs/adr/AD-006-faq-sem-ollama.md)

### AD-007
- **Decision**: A recusa é uma frase fixa. O servidor a detecta e devolve `no_context`, venha da nota mínima ou da LLM.
- **Reason**: ver o ADR
- **Trade-off**: ver o ADR
- **Scope**: `chat/`, tela e eval
- **Date**: 2026-12-27
- **Status**: active
- **ADR**: [docs/adr/AD-007-recusa-fixa.md](../docs/adr/AD-007-recusa-fixa.md)

### AD-008
- **Decision**: Versões dos pacotes .NET na linha 10.x.
- **Reason**: as versões mais novas exigiam a linha 11.x
- **Trade-off**: não registrado
- **Scope**: back-end em .NET, que não existe mais
- **Date**: 2026-12-27
- **Status**: superseded by AD-012

### AD-009
- **Decision**: `POST /api/dev/search` existe só com `SUPPORT_ENVIRONMENT=development`.
- **Reason**: ver o ADR
- **Trade-off**: ver o ADR
- **Scope**: `retrieval/` e `eval/`
- **Date**: 2026-12-27
- **Status**: active
- **ADR**: [docs/adr/AD-009-busca-de-desenvolvimento.md](../docs/adr/AD-009-busca-de-desenvolvimento.md)

### AD-010
- **Decision**: Tarefas em paralelo nascem da branch da sua dependência e fazem `git merge` da tarefa anterior da pilha antes do PR.
- **Reason**: complementa a AD-002 sem reescrever histórico
- **Trade-off**: não registrado
- **Scope**: branches e PRs
- **Date**: 2026-12-27
- **Status**: active

### AD-011
- **Decision**: O agente não amplia as próprias permissões: `.claude/settings.json` leva só bloqueios, e as liberações são sugestão em `docs/permissoes-sugeridas.md`.
- **Reason**: liberar comandos é decisão do dono
- **Trade-off**: sem liberações, o `claude -p` do `scripts/run-agent.sh` tem comandos negados
- **Scope**: `.claude/`
- **Date**: 2026-12-27
- **Status**: active

### AD-012
- **Decision**: Back-end em Python, por decisão do dono. Substitui o .NET do PLANO original e a AD-008.
- **Reason**: ver o ADR
- **Trade-off**: ver o ADR
- **Scope**: `backend/`
- **Date**: 2026-12-27
- **Status**: active
- **ADR**: [docs/adr/AD-012-backend-em-python.md](../docs/adr/AD-012-backend-em-python.md)

### AD-013
- **Decision**: Valores de variáveis de ambiente nunca são commitados; `.env.example` só com nomes e valores vazios.
- **Reason**: regra do dono
- **Trade-off**: os padrões ficam em `settings.py`, e não no exemplo
- **Scope**: configuração
- **Date**: 2026-12-27
- **Status**: active

### AD-014
- **Decision**: O dev sênior valida com os MCPs `mcp-tools-py` e `mcp-server-analyzer`, mais `bandit`, `pip-audit` e testes em sandbox local sem rede.
- **Reason**: o Python Code Validator exige chave paga e envia o código a um servidor externo
- **Trade-off**: `pylint`, `pytest-json-report` e `pytest-xdist` entram no venv só por causa do MCP
- **Scope**: revisão de código
- **Date**: 2026-12-27
- **Status**: active

### AD-015
- **Decision**: IA com `langchain-core`, `langchain-ollama` e `InMemoryVectorStore`.
- **Reason**: ver o ADR
- **Trade-off**: ver o ADR
- **Scope**: `ai/`, `indexing/`, `retrieval/`, `chat/`
- **Date**: 2026-12-27
- **Status**: active
- **ADR**: [docs/adr/AD-015-langchain-e-indice-em-memoria.md](../docs/adr/AD-015-langchain-e-indice-em-memoria.md)

### AD-016
- **Decision**: `uv.lock` versionado e `exclude-newer` com data fixa: só entram pacotes com algumas semanas de publicação.
- **Reason**: ver o ADR
- **Trade-off**: ver o ADR
- **Scope**: dependências do back-end e MCPs
- **Date**: 2026-12-27
- **Status**: active
- **ADR**: [docs/adr/AD-016-corte-de-data-das-dependencias.md](../docs/adr/AD-016-corte-de-data-das-dependencias.md)

### AD-017
- **Decision**: Variáveis com prefixo `SUPPORT_`. Padrões e limites ficam em `settings.py` e na tabela do design.
- **Reason**: não colidir com as variáveis do próprio Ollama
- **Trade-off**: não registrado
- **Scope**: configuração
- **Date**: 2026-12-27
- **Status**: active

### AD-018
- **Decision**: Nota mínima de 0,43: entre as notas com 95% de acerto, vale a que mais recusa. Trocar o modelo de embedding ou editar a base exige medir de novo.
- **Reason**: ver o ADR
- **Trade-off**: ver o ADR
- **Scope**: `retrieval/`, `knowledge-base/` e `eval/`
- **Date**: 2026-12-27
- **Status**: active
- **ADR**: [docs/adr/AD-018-nota-minima.md](../docs/adr/AD-018-nota-minima.md)

### AD-019
- **Decision**: A meta de recusa de 100% e a pergunta que falha (E23, cartão de débito) não mudam para bater a meta.
- **Reason**: a T8 usou as 3 tentativas do AGENTS.md, e o próximo passo é decisão do dono
- **Trade-off**: a EVAL-05 e a CONV-04 ficam sem cumprir
- **Scope**: `eval/`
- **Date**: 2026-12-27
- **Status**: active

### AD-020
- **Decision**: Só a busca usa a pergunta reescrita. A LLM de resposta recebe a pergunta original e o histórico.
- **Reason**: ver o ADR
- **Trade-off**: ver o ADR
- **Scope**: `retrieval/` e `chat/`
- **Date**: 2026-12-27
- **Status**: active
- **ADR**: [docs/adr/AD-020-reescrita-so-na-busca.md](../docs/adr/AD-020-reescrita-so-na-busca.md)

### AD-021
- **Decision**: Nada mais é enviado às branches T2 a T5. Correção de tarefa que já está na `main` ganha branch e PR próprios.
- **Reason**: elas foram reescritas no GitHub depois do merge dos PRs 2 a 6
- **Trade-off**: não registrado
- **Scope**: branches e PRs
- **Date**: 2026-12-27
- **Status**: active

### AD-022
- **Decision**: O dono aprovou a lista de `docs/melhorias.md`. Só começam os itens que não dependem de outra decisão: M1, M2a, M7 e M8.
- **Reason**: as perguntas 1 a 6 do documento seguiam abertas
- **Trade-off**: M2b, M4a, M4b e M5 ficaram à espera (a AD-023 liberou M4a e M4b)
- **Scope**: melhorias
- **Date**: 2026-12-27
- **Status**: active

### AD-023
- **Decision**: O dono aprovou as regras fictícias da pergunta 2 de `docs/melhorias.md`: erro da loja, atraso, embalagem e chat humano. Viraram KB-08 a KB-11, nas tarefas T15 e T16.
- **Reason**: sem as regras, a base não respondia a esses casos
- **Trade-off**: não registrado
- **Scope**: `knowledge-base/`
- **Date**: 2026-12-27
- **Status**: active

### AD-024
- **Decision**: Mensagem que é inteira um cumprimento, agradecimento ou despedida recebe resposta fixa, sem reescrita, busca nem LLM.
- **Reason**: ver o ADR
- **Trade-off**: ver o ADR
- **Scope**: `chat/`
- **Date**: 2026-12-27
- **Status**: active
- **ADR**: [docs/adr/AD-024-resposta-fixa-a-cumprimentos.md](../docs/adr/AD-024-resposta-fixa-a-cumprimentos.md)

### AD-025
- **Decision**: Cada melhoria nova ganha feature própria em `.specs/features/<slug>/`. A `suporte-rag` não é dividida agora. Proposta do coordenador, confirmada pelo dono em 2026-12-27.
- **Reason**: spec, design e tarefas em um arquivo só passaram de 300, 600 e 500 linhas
- **Trade-off**: a `suporte-rag` continua acima do limite de 100 linhas. Dividi-la obrigaria a conferir de novo a rastreabilidade dos critérios
- **Scope**: `.specs/`
- **Date**: 2026-12-27
- **Status**: active

### AD-026
- **Decision**: Decisão de arquitetura ou de dependência ganha ADR em `docs/adr/`, com o mesmo número daqui. O dono pediu que os agentes consultem ADRs; a regra de quando criar um foi proposta do coordenador, confirmada pelo dono em 2026-12-27.
- **Reason**: o contexto e as alternativas se perdiam em uma linha
- **Trade-off**: mais um arquivo para manter a cada decisão desse tipo
- **Scope**: `docs/adr/`
- **Date**: 2026-12-27
- **Status**: active

## Handoff

- **Feature**: `.specs/features/suporte-rag/`
- **Phase / Task**: T17, specs e harness. A T16 e a T13 estão pausadas pelo dono até a T17 terminar
- **Completed**: T1 a T12, T14 e T15, na `main` em `a0e61ef`. Verificação da `suporte-rag`: FAIL, 71 de 78. Não cumpridos: EVAL-05 e CONV-04 (E23), KB-07 (E45), OPS-05 (ruleset) e OPS-03, corrigida e conferida depois, na T17. Sem prova: UI-11 e OPS-06
- **In-progress**: T16 no PR #19, rascunho. A última frase autorizada venceu e está em `0c44241`, sem push; faltam o eval completo, os documentos e o QA
- **Next step**: PR da T17 e merge pelo dono; depois, T18 (`.specs/features/provas-que-faltam/`), T16 e a T13 em feature própria
- **Blockers**: respostas do dono, na lista de [limites conhecidos](../docs/limites-conhecidos.md#esperam-o-dono)
- **Uncommitted files**: nenhum
- **Branch**: `agent/t17-harness-specs`
