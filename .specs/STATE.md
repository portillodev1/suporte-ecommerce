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
- **AD-008** Pacotes na linha 10.x: `Microsoft.Extensions.AI` 10.8.0, `OllamaSharp` 5.5.3, `InMemory` 1.0.0. As versões mais novas exigem a linha 11.x; os três só sobem juntos.
- **AD-009** `POST /api/dev/search` existe só em Development, para o eval calibrar a nota mínima sem projeto extra.
- **AD-010** Tarefas em paralelo nascem da branch da sua dependência e fazem `git merge` da tarefa anterior da pilha antes do PR. Complementa a AD-002, sem reescrever histórico.
- **AD-011** O agente não amplia as próprias permissões: na T2, `.claude/settings.json` leva só os bloqueios (`gh pr merge`, force push). A lista de comandos liberados do PLANO vira sugestão em `docs/permissoes-sugeridas.md`, para o dono aplicar.

## Handoff
- **Feature**: `.specs/features/suporte-rag/` (spec, design com contratos, tasks).
- **Fase**: planejamento concluído, nenhum código escrito.
- **Próximo passo**: T1. Depois, em paralelo: T2, T3 e T7. Em seguida T4 e T5, T6, T8, T9, T10.
- **Leitura mínima para um dev**: a tarefa em `tasks.md`, os critérios citados e, no `design.md`, contratos, armadilhas e a seção do seu módulo.
- **Ambiente**: Ollama no ar com `gemma4:12b` e `bge-m3`. Só um agente por vez usa o Ollama.
- **GitHub**: `portillodev1/suporte-ecommerce-rag`, público, autorizado pelo dono; ruleset da `main` entra na T2.
- **Pendências**: nota mínima 0,45 é provisória até a T8.
- **Bloqueios**: nenhum.
- **Branch**: `agent/t0-planejamento`, criada da `main`.
