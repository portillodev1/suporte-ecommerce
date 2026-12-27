# STATE

Memória do projeto. Toda sessão nova lê este arquivo primeiro.

## Decisions
- **AD-001** Autonomia: o dono autorizou codar, testar e commitar sem confirmação. O merge dos PRs é só dele.
- **AD-002** O trabalho não espera merge: cada tarefa parte da branch da anterior (PRs empilhados), um PR por tarefa. Feedback do dono em PR vira tarefa separada.
- **AD-003** Papéis em subagents separados: PM, devs (até 3), QA, dev sênior (revisão antes do PR) e QA-cliente (etapa final). Quem implementa não valida.
- **AD-004** Front-end em Angular, a escolha padrão do PLANO.md.
- **AD-005** Código, JSON da API e chaves de configuração em inglês. Conteúdo, cabeçalho dos documentos, textos de tela e documentação em português.
- **AD-006** A base de conhecimento é lida e validada antes de a API subir, e a FAQ funciona sem Ollama. O indexador tenta de novo a cada 10 s até ficar pronto. Motivo: a ordem de abrir a API e o Ollama não deve importar.
- **AD-007** A recusa é uma frase fixa. O servidor a detecta e devolve `no_context`, venha da nota mínima ou da LLM. Motivo: sem isso o eval não mede a recusa.
- **AD-008** Substituída pela AD-012 (versões dos pacotes .NET).
- **AD-009** `POST /api/dev/search` existe só com `SUPPORT_ENVIRONMENT=development`, para o eval calibrar a nota mínima sem projeto extra.
- **AD-010** Tarefas em paralelo nascem da branch da sua dependência e fazem `git merge` da tarefa anterior da pilha antes do PR. Complementa a AD-002, sem reescrever histórico.
- **AD-011** O agente não amplia as próprias permissões: na T2, `.claude/settings.json` leva só os bloqueios (`gh pr merge`, force push). A lista de comandos liberados do PLANO vira sugestão em `docs/permissoes-sugeridas.md`, para o dono aplicar.
- **AD-012** Back-end em Python, por decisão do dono em 2026-12-27. Substitui o .NET do PLANO original e a AD-008.
- **AD-013** Valores de variáveis de ambiente nunca são commitados; `.env.example` só com nomes e valores vazios (regra do dono).
- **AD-014** O dev sênior valida com os MCPs `mcp-tools-py` e `mcp-server-analyzer`. O Python Code Validator ficou de fora: a execução exige chave paga e envia o código a um servidor externo. No lugar: `bandit`, `pip-audit` e testes em sandbox local sem rede.
- **AD-015** IA com `langchain-core`, `langchain-ollama` e `InMemoryVectorStore`. Motivo: troca de provedor e busca com nota já prontas. O cliente `ollama` puro exigiria escrevê-las; o ChromaDB traz infraestrutura que o PLANO dispensa.
- **AD-016** `uv.lock` versionado e `exclude-newer = "2026-12-01"`: só entram pacotes com algumas semanas de publicação. Correção de segurança mais nova avança a data, com justificativa no PR.
- **AD-017** Variáveis com prefixo `SUPPORT_`, para não colidir com as do próprio Ollama. Padrões e limites ficam em `settings.py` e na tabela do design.

## Handoff
- **Feature**: `.specs/features/suporte-rag/` (spec, design com contratos, tasks).
- **Fase**: T1 no PR #2, validada pelo QA e pelo dev sênior. T2 no PR empilhado sobre ela. T3, T4 e T5 implementadas e em validação; T6 e T7 em desenvolvimento.
- **Próximo passo**: corrigir os achados de T3 a T5, abrir os PRs em ordem numérica, validar T6 e T7; depois T8, T9 e T10. Em seguida, QA-cliente e conversa PM e dev sobre melhorias.
- **Leitura mínima para um dev**: a tarefa em `tasks.md`, os critérios citados e, no `design.md`, contratos, armadilhas e a seção do seu módulo.
- **Base pronta para T3, T4 e T5**: cada um altera só a sua pasta em `src/support_api/` e em `tests/`. Fixtures `make_app`, `make_context` e `client` em `tests/conftest.py`; fakes em `tests/fakes.py`. Rotas com corpo de chat usam `Depends(ready_chat_request)`.
- **Gate**: `scripts/check.sh all`, cerca de 10 s. O `pip-audit` precisa de rede.
- **Ambiente**: Ollama com `gemma4:12b` e `bge-m3`. Só um agente por vez usa o Ollama.
- **GitHub**: `portillodev1/suporte-ecommerce-rag`, público, autorizado pelo dono; o ruleset da `main` é criado depois do primeiro CI verde.
- **Descartada**: branch local `agent/t1-esqueleto` (versão .NET). O front já foi reaproveitado.
- **Pendências**: `orjson` excluído por falhas sem correção (ver tabela de versões do design), rever quando sair versão nova; nota mínima 0,45 é provisória até a T8.
- **Bloqueios**: nenhum.
- **Branches**: uma por tarefa, `agent/t<n>-...`, cada uma com `git merge` da anterior, em `.worktrees/T<n>`. Merge dos PRs só com "Create a merge commit".
