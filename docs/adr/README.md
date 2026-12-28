# Decisões de arquitetura (ADRs)

Um arquivo por decisão de arquitetura ou de dependência, para quem precisa saber **por que** algo é assim. O número é o mesmo do [`STATE.md`](../../.specs/STATE.md), que guarda todas as decisões do projeto, em resumo.

Antes de mudar algo da coluna "Leia antes de", abra o ADR.

| ADR | Decisão | Leia antes de |
| --- | --- | --- |
| [AD-006](AD-006-faq-sem-ollama.md) | FAQ sem Ollama e indexação que tenta de novo | Mudar a inicialização, a prontidão ou a indexação |
| [AD-007](AD-007-recusa-fixa.md) | Recusa com frase fixa e `no_context` | Mudar a recusa, o prompt ou os eventos do chat |
| [AD-009](AD-009-busca-de-desenvolvimento.md) | Busca de desenvolvimento para calibrar | Mudar `/api/dev/search` ou o script do eval |
| [AD-012](AD-012-backend-em-python.md) | Back-end em Python | Trocar linguagem ou framework |
| [AD-015](AD-015-langchain-e-indice-em-memoria.md) | LangChain e índice em memória | Trocar a biblioteca de IA ou o banco vetorial |
| [AD-016](AD-016-corte-de-data-das-dependencias.md) | Dependências com data de corte | Adicionar ou atualizar pacote |
| [AD-018](AD-018-nota-minima.md) | Nota mínima de 0,43 | Mudar a nota, o modelo de embedding ou a base |
| [AD-020](AD-020-reescrita-so-na-busca.md) | Pergunta reescrita só na busca | Mudar a reescrita ou o histórico |
| [AD-024](AD-024-resposta-fixa-a-cumprimentos.md) | Resposta fixa a cumprimentos | Mudar a lista ou criar outro atalho no chat |

## Como criar

1. Registre a decisão no `STATE.md` com o próximo número livre, no formato das outras. Número não é reaproveitado.
2. Se for de arquitetura ou dependência, crie `AD-NNN-resumo.md` com os campos Status, Data e Decisores e as seções Contexto, Decisão, Alternativas consideradas e Consequências.
3. Escreva só o que tem fonte. O que ninguém anotou fica como "não registrado".
4. Ligue o ADR neste índice e no campo `ADR` do `STATE.md`.

## Como mudar

Um ADR aceito não é reescrito. Para mudar a decisão, crie outra com número novo. A antiga fica com `superseded by AD-NNN` no `STATE.md` e `substituído por AD-NNN` no ADR.

`node scripts/harness.mjs` confere os campos, o índice e as ligações.
