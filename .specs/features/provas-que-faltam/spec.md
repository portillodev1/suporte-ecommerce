# Provas que faltam: especificação

Testes para comportamento que já existe e que ninguém percebe se quebrar. Origem: [validation.md](../suporte-rag/validation.md) da `suporte-rag`, em que 6 de 37 mutantes sobreviveram.

## Problem Statement

As regras de recusa do prompt, o motivo do 503 do chat, a prontidão depois que o Ollama cai e o uso pelo teclado podem ser apagados do código, e o gate continua verde. Só o eval manual ou o QA à mão perceberiam.

## Goals

- [ ] Os 6 mutantes vivos passam a ser detectados pelo gate, sem Ollama.
- [ ] O que não dá para provar sem navegador fica escrito, com o roteiro manual.

## Out of Scope

| Item | Motivo |
| --- | --- |
| Mudar prompt, back-end, tela ou base | Só faltam testes. Se um teste revelar defeito, ele vira tarefa própria |
| Provar que o modelo obedece ao prompt | Só o eval, com o modelo real, mede isso (SEC-01, 6 perguntas) |
| Teste em navegador real | Pede dependência nova, como o Playwright, e baixar um navegador no CI. Seria outra tarefa, com ADR |
| E23, E45, ruleset e clone limpo | Têm issue própria; os dois primeiros e o ruleset dependem de decisão |
| Mudar critérios da `suporte-rag` | Decisão do dono (L29) |

## Assumptions & Open Questions

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- |
| Como testar uma regra do prompt | Conferir o trecho que contém a regra, um caso por regra | É o que o gate consegue provar sem modelo. Mudar o texto de propósito exige mudar o teste e rodar o eval | n |
| Teclado sem navegador | Conferir `tabIndex`, elemento nativo e estilo calculado no jsdom | Medido em 2026-12-27 no jsdom instalado: ele calcula `tabIndex` e `:focus-visible`, mas Tab não move o foco e Enter não abre o `details` | n |
| Medida do foco visível | Contorno sólido de pelo menos 3 px | É o valor atual de `styles.css`, conferido à mão pelo QA e pelo verificador | n |

**Open questions:** none. O que depende do dono está fora do escopo.

## User Stories

### P1: Regressão silenciosa vira falha no gate

**User Story**: Como dono do projeto, quero que o gate falhe quando uma regra de segurança, de erro ou de acesso é apagada, para não descobrir em produção.

**Why P1**: As regras do prompt são a segunda barreira da recusa (AD-007).

**Acceptance Criteria**:

1. **PROVA-01** IF uma das três condições de recusa sai do prompt de sistema THEN a suíte do back-end SHALL falhar, com um caso por condição: pedido de ver ou mudar as regras, pedido fora da loja e trechos que não respondem.
2. **PROVA-02** IF a ordem de ignorar pedidos para mudar as regras, assumir outro papel ou revelar o texto sai do prompt de sistema THEN a suíte do back-end SHALL falhar.
3. **PROVA-03** WHILE a aplicação não está pronta por `ollama_unavailable`, `model_missing` ou `indexing_failed` THE `/api/chat` SHALL responder 503 `not_ready` com o motivo atual, provado para cada um dos três.
4. **PROVA-04** WHEN o embedding da pergunta falha depois da indexação THEN `/api/chat` SHALL responder 503 `ollama_unavailable` e `/health/ready` SHALL continuar 200, provado no mesmo teste.
5. **PROVA-05** IF a pergunta da FAQ deixa de ser um `summary` nativo com `tabIndex` 0 THEN a suíte do front SHALL falhar.
6. **PROVA-06** WHILE o chat responde THE botão "Parar" SHALL ser um `button` habilitado com `tabIndex` 0, provado em teste.
7. **PROVA-07** IF o contorno de `:focus-visible` some ou fica com menos de 3 px em `summary`, link, botão, campo ou conversa THEN o gate SHALL falhar. A seção `.faq`, que só recebe foco por código, é exceção.
8. **PROVA-08** WHEN B07, B23, B24, B25, F08 e F09 são reaplicados em cópia, um por vez, THEN o gate SHALL detectar os 6.

**Independent Test**: reaplicar os 6 mutantes do `validation.md` em uma cópia e rodar as suítes.

## Edge Cases

- IF um componente sobrescreve o contorno com `outline: none` THEN a PROVA-07 SHALL acusar, mesmo com a regra global intacta.
- IF a quebra de linha do prompt muda sem mudar o texto enviado THEN a PROVA-01 e a PROVA-02 SHALL continuar passando.

## O que continua sem prova automática

Ordem real do Tab, abrir a FAQ com Enter, contorno coberto por outro elemento e contraste na tela. O verificador repete à mão, em 1280 e 375 px: Tab até a FAQ, Enter abre, Tab até o chat, digitar, Enter envia, Shift+Tab até "Parar", Enter para. Por isso a UI-11 só vira `Verified` com o roteiro registrado no `validation.md`.

## Requirement Traceability

| Requirement ID | Story | Task | Status |
| --- | --- | --- | --- |
| PROVA-01 | Regressão silenciosa | T18 | In Tasks |
| PROVA-02 | Regressão silenciosa | T18 | In Tasks |
| PROVA-03 | Regressão silenciosa | T18 | In Tasks |
| PROVA-04 | Regressão silenciosa | T18 | In Tasks |
| PROVA-05 | Regressão silenciosa | T18 | In Tasks |
| PROVA-06 | Regressão silenciosa | T18 | In Tasks |
| PROVA-07 | Regressão silenciosa | T18 | In Tasks |
| PROVA-08 | Regressão silenciosa | T18 | In Tasks |

**Coverage:** 8 total, 8 mapeados para tarefas, 0 sem tarefa.

## Success Criteria

- [ ] 6 de 6 mutantes detectados, sem mudança em código de produção.
