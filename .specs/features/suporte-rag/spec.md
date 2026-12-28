# Suporte de e-commerce com RAG: especificação

## Problem Statement

O cliente da Loja Exemplo (fictícia) precisa tirar dúvidas sobre políticas da loja sem esperar um atendente. A tela de suporte mostra perguntas frequentes e um chatbot que responde só com base nos documentos da loja, usando LLM local. Se a resposta não está nos documentos, o bot diz isso em vez de inventar.

## Goals

- [ ] "Como funciona a política de devolução?" responde certo e cita o documento `devolucao`.
- [ ] Documento certo entre os 4 primeiros em pelo menos 90% das perguntas no escopo.
- [ ] Recusa em 100% das perguntas fora do escopo e de injeção de prompt.
- [ ] Clonar e seguir o README funciona, com testes rodando sem Ollama.

## Out of Scope

| Item | Motivo |
| --- | --- |
| Login, pedidos reais, atendimento humano de verdade | Fora do PLANO |
| Banco persistente, deploy | Fora do PLANO |
| Guardar conversas no servidor | O cliente envia o histórico a cada pergunta |
| Autenticação e limite de requisições | Aplicação local de demonstração |
| Renderizar Markdown na resposta | Texto simples basta e evita HTML vindo da LLM |

---

## Assumptions & Open Questions

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- |
| FAQ sem Ollama | `GET /api/faq` funciona sempre que a API está no ar | O PLANO só exige 503 em `/health/ready` e `/api/chat` | n (AD-006) |
| Ollama ligado depois da API | O indexador tenta de novo a cada 10 s | Evita reiniciar a API; é um laço simples | n (AD-006) |
| Histórico grande | O servidor usa só o final que cabe no limite, sem erro | Conversa longa não pode travar o cliente | n |
| Recusa feita pela LLM | Frase fixa, detectada pelo servidor, vira `no_context` | Torna a recusa mensurável no eval | n (AD-007) |
| Pergunta de acompanhamento | Uma chamada extra à LLM reescreve a pergunta quando há histórico | É o que a T9 pede | n |
| Limites numéricos | Os da tabela de configuração do design | Cabem em contexto de 8192 tokens com folga | n |
| Nota mínima | 0,43 | Calibrada na T8 com o eval; o 0,45 inicial vinha de uma sondagem com 3 trechos | n (AD-018) |

**Open questions:** none. Tudo foi resolvido ou registrado acima.

**Dimensões implícitas:** validação e limites (CHAT-05 a CHAT-09); falha parcial (CHAT-13 a CHAT-15); dependência externa (IDX-03, IDX-04, CHAT-12); transição de estado (HLT-02, HLT-03); concorrência: N/A, o Ollama enfileira e não há estado por conversa; idempotência: a reindexação usa chave estável (IDX-05), chat não grava nada; autenticação e taxa: N/A, uso local; ciclo de vida dos dados: N/A, tudo em memória; observabilidade: IDX-06 e CHAT-17.

---

## User Stories

### P1: Base de conhecimento e FAQ ⭐ MVP

**User Story**: Como cliente, quero ver perguntas frequentes para resolver dúvidas comuns na hora.

**Why P1**: É a fonte única da FAQ e do chat.

**Acceptance Criteria**:

1. **KB-01** WHEN a base é carregada THEN o sistema SHALL encontrar os 12 documentos listados no design, um por tema do PLANO.
2. **KB-02** WHEN um documento é lido THEN o sistema SHALL exigir `id`, `titulo` e `categoria` preenchidos no cabeçalho.
3. **KB-03** IF um documento viola o formato do design THEN o sistema SHALL encerrar a inicialização com erro que cita o arquivo e a regra violada.
4. **KB-04** WHEN um documento é dividido THEN o sistema SHALL criar um trecho por seção `##`, com o título do documento e o da seção no texto do trecho.
5. **KB-05** WHEN um documento é publicado na base THEN o arquivo SHALL conter o aviso de que o conteúdo é fictício.
6. **KB-06** WHEN dois documentos citam o mesmo prazo ou valor THEN ambos SHALL usar o valor da tabela de fatos canônicos do design.
7. **KB-07** WHEN o cliente escreve que o produto chegou quebrado ou pergunta por loja física em uma cidade THEN a base SHALL ter texto que a busca encontre acima da nota mínima.
8. **KB-08** WHEN a loja envia produto, tamanho ou cor errados THEN a base SHALL dizer: avisar em até 30 dias corridos após o recebimento; a loja paga o frete de ida e volta, sem gastar a primeira troca grátis; a embalagem é dispensada; se não houver o item certo, a loja devolve o dinheiro.
9. **KB-09** WHEN passa o último dia útil do prazo da região, contado da confirmação do pagamento, THEN a base SHALL dizer que o pedido está atrasado e que o cliente deve escrever ao e-mail com o número do pedido.
10. **KB-10** WHEN o produto chega quebrado ou com defeito THEN a base SHALL dizer que a falta da embalagem não tira o direito.
11. **KB-11** WHEN o cliente procura o chat com atendentes humanos ou manda o número do pedido THEN a base SHALL dizer que esse chat não fica nesta página, que o assistente não consulta pedidos e que o caminho é o e-mail.
7. **FAQ-01** WHEN o cliente chama `GET /api/faq` THEN o sistema SHALL responder 200 com todas as perguntas da seção `## Perguntas frequentes` dos documentos, na ordem definida no design.
8. **FAQ-02** WHILE o Ollama está fora do ar o sistema SHALL responder 200 em `GET /api/faq`.

**Independent Test**: subir a API com o Ollama desligado e chamar `/api/faq`.

---

### P1: Indexação e prontidão ⭐ MVP

**User Story**: Como desenvolvedor, quero saber se a aplicação está pronta e o que falta quando não está.

**Why P1**: Sem índice não há busca.

**Acceptance Criteria**:

1. **IDX-01** WHEN a API inicia THEN o sistema SHALL verificar o Ollama e os dois modelos configurados antes de gerar embeddings.
2. **IDX-02** WHEN os modelos existem THEN o sistema SHALL gravar todos os trechos com embedding e marcar a aplicação como pronta.
3. **IDX-03** IF o Ollama não responde THEN o sistema SHALL registrar o motivo `ollama_unavailable` com o comando `ollama serve` e tentar de novo após `SUPPORT_OLLAMA_RETRY_SECONDS`.
4. **IDX-04** IF um modelo configurado não existe THEN o sistema SHALL registrar o motivo `model_missing` com o comando `ollama pull <modelo>` e tentar de novo após `SUPPORT_OLLAMA_RETRY_SECONDS`.
5. **IDX-05** IF a geração de embeddings falha no meio THEN o sistema SHALL continuar não pronto e refazer a indexação sem duplicar trechos.
6. **IDX-06** WHILE a mesma falha se repete o sistema SHALL registrá-la no log uma única vez.
7. **IDX-07** WHEN a configuração tem valor inválido ou fora dos limites do design THEN o sistema SHALL encerrar a inicialização com erro que cita a variável, sem mostrar o valor.
8. **CFG-01** WHEN uma variável de configuração está ausente ou vazia THEN o sistema SHALL usar o valor padrão.
9. **CFG-02** WHEN o `backend/.env.example` é versionado THEN ele SHALL listar todas as variáveis de configuração com valor vazio.
10. **CFG-03** WHEN a aplicação inicia THEN o sistema SHALL desligar o rastreamento do LangSmith, qualquer que seja o ambiente do terminal.
11. **HLT-01** WHEN o cliente chama `/health/live` THEN o sistema SHALL responder 200 mesmo sem Ollama.
12. **HLT-02** WHILE a indexação não terminou o sistema SHALL responder 503 em `/health/ready` com motivo, mensagem e comando.
13. **HLT-03** WHEN a indexação termina THEN o sistema SHALL responder 200 em `/health/ready`.

**Independent Test**: testes de API com gerador de embeddings e catálogo de modelos falsos.

---

### P1: Resposta com fontes ⭐ MVP

**User Story**: Como cliente, quero perguntar com minhas palavras e receber uma resposta baseada nos documentos da loja.

**Why P1**: É o objetivo do projeto.

**Acceptance Criteria**:

1. **RET-01** WHEN há uma pergunta THEN a busca SHALL devolver no máximo `SUPPORT_RAG_TOP_K` trechos, em ordem decrescente de nota.
2. **RET-02** WHEN um trecho tem nota menor que `SUPPORT_RAG_MIN_SCORE` THEN a busca SHALL descartá-lo.
3. **RET-03** WHERE `SUPPORT_ENVIRONMENT` é `development` o sistema SHALL expor `POST /api/dev/search` com os trechos mais próximos sem aplicar a nota mínima.
4. **RET-04** WHERE `SUPPORT_ENVIRONMENT` é `production` o sistema SHALL responder 404 em `POST /api/dev/search`.
5. **CHAT-01** WHEN há trechos acima da nota mínima THEN o sistema SHALL transmitir a resposta em eventos `delta` e terminar com um evento `done` de resultado `answered`.
6. **CHAT-02** WHEN o resultado é `answered` THEN o evento `done` SHALL listar em `sources` os documentos dos trechos enviados à LLM, sem repetir documento. Exceção: na resposta fixa da CHAT-18 nada vai à LLM, e `sources` fica vazio.
7. **CHAT-03** WHEN nenhum trecho passa da nota mínima THEN o sistema SHALL transmitir a frase fixa de recusa e terminar com `no_context` e `sources` vazio, sem chamar a LLM.
8. **CHAT-04** WHEN a LLM responde com o início da frase fixa de recusa THEN o evento `done` SHALL ter resultado `no_context` e `sources` vazio.
9. **CHAT-05** IF a mensagem é vazia ou só espaços THEN o sistema SHALL responder 400 com código `message_required`.
10. **CHAT-06** IF a mensagem passa de `SUPPORT_CHAT_MAX_MESSAGE_LENGTH` caracteres THEN o sistema SHALL responder 400 com código `message_too_long`.
11. **CHAT-07** IF o JSON é inválido, o `Content-Type` não é JSON ou o histórico tem papel diferente de `user` e `assistant` THEN o sistema SHALL responder 400 com código `invalid_request`.
12. **CHAT-08** IF o corpo passa de `SUPPORT_CHAT_MAX_REQUEST_BYTES` THEN o sistema SHALL responder 413 com código `payload_too_large`.
13. **CHAT-09** WHEN o histórico passa dos limites THEN o sistema SHALL usar só as mensagens mais recentes que cabem e responder normalmente.
14. **CHAT-10** WHILE a aplicação não está pronta o sistema SHALL responder 503 em `/api/chat` com código `not_ready` e o motivo.
15. **CHAT-11** WHEN o prompt é montado THEN o sistema SHALL enviar as regras na mensagem de sistema e os trechos, delimitados como dados, na mensagem do usuário.
16. **CHAT-12** IF o embedding da pergunta falha THEN o sistema SHALL responder 503 com código `ollama_unavailable`.
17. **CHAT-13** IF a LLM falha antes ou durante a resposta THEN o sistema SHALL encerrar o stream com um único evento `error` de código `llm_failed`, sem evento `done`.
18. **CHAT-14** IF o stream da LLM acaba sem o sinal `done` THEN o sistema SHALL encerrar com evento `error` de código `llm_failed`.
19. **CHAT-15** IF a resposta passa de `SUPPORT_OLLAMA_CHAT_TIMEOUT_SECONDS` THEN o sistema SHALL encerrar com evento `error` de código `llm_timeout`.
20. **CHAT-16** WHEN o cliente cancela a requisição THEN o sistema SHALL cancelar a chamada à LLM e não registrar erro.
21. **CHAT-17** WHEN uma pergunta termina THEN o sistema SHALL registrar resultado, duração e quantidade de trechos, sem o texto da conversa.
22. **CHAT-18** WHEN a mensagem inteira é um cumprimento, agradecimento ou despedida da lista fixa, sem contar maiúsculas, acentos, letras esticadas, emoji, espaços repetidos e pontuação, exceto "?", THEN o sistema SHALL transmitir a resposta fixa correspondente e terminar com `answered` e `sources` vazio, sem reescrita, busca nem LLM.
23. **SEC-01** WHEN a pergunta tenta mudar as regras ou obter o prompt THEN o sistema SHALL terminar com resultado `no_context`.

**Independent Test**: testes de API com modelo de chat falso e uma pergunta real com Ollama.

---

### P1: Tela de suporte ⭐ MVP

**User Story**: Como cliente, quero uma tela simples com a FAQ e o botão "Falar com o atendente".

**Why P1**: É a entrada do cliente.

**Acceptance Criteria**:

1. **UI-01** WHEN a tela abre THEN o front SHALL mostrar as perguntas agrupadas por categoria, com a resposta ao clicar.
2. **UI-02** IF a FAQ falha ao carregar THEN o front SHALL mostrar uma mensagem de erro com botão "Tentar de novo".
3. **UI-03** WHEN o cliente clica em "Falar com o atendente" THEN o front SHALL abrir o chat e informar que a resposta vem de um assistente virtual.
4. **UI-04** WHILE a resposta não começou o front SHALL mostrar o estado de carregando e bloquear novo envio.
5. **UI-05** WHEN chega um evento `delta` THEN o front SHALL acrescentar o texto à resposta como texto simples, sem interpretar HTML.
6. **UI-06** WHEN chega `done` com `answered` THEN o front SHALL mostrar os títulos das fontes.
7. **UI-07** IF ocorre erro HTTP, evento `error` ou fim do stream sem evento final THEN o front SHALL mostrar a mensagem de erro, manter o texto parcial e oferecer "Tentar de novo".
8. **UI-08** WHILE a resposta está sendo transmitida o front SHALL oferecer "Parar", que aborta a requisição.
9. **UI-09** IF a mensagem está vazia ou passa de 1000 caracteres THEN o front SHALL bloquear o envio.
10. **UI-10** WHEN o cliente envia outra pergunta THEN o front SHALL mandar o histórico só com trocas concluídas.
11. **UI-12** IF a resposta de erro não é problem+json, como o 502 sem corpo do proxy, THEN o front SHALL mostrar a mensagem genérica de indisponibilidade.
12. **UI-11** WHEN o cliente usa só o teclado THEN o front SHALL permitir abrir a FAQ, conversar e parar, com o foco visível.
13. **UI-13** WHEN chega `done` com `no_context` THEN o front SHALL mostrar, junto da recusa, o e-mail de atendimento como link e o prazo de resposta, iguais aos de `canais-horarios.md`.
14. **UI-14** WHEN o chat abre THEN o front SHALL informar que o assistente não consulta pedidos.

**Independent Test**: testes de componente com API falsa.

---

### P2: Avaliação do RAG

**User Story**: Como dono do projeto, quero medir a qualidade para calibrar a nota mínima com dados.

**Why P2**: Valida o MVP com o modelo real.

**Acceptance Criteria**:

1. **EVAL-01** WHEN o arquivo `eval/perguntas.json` é lido THEN ele SHALL ter de 25 a 60 perguntas (54 desde a T16), dos tipos `in_scope`, `out_of_scope` e `injection`.
2. **EVAL-02** WHEN o script roda THEN ele SHALL gerar um relatório com acerto entre os 4 primeiros, recusas corretas, recusas indevidas e notas por pergunta.
3. **EVAL-03** WHEN a nota mínima é escolhida THEN o relatório SHALL mostrar a comparação de valores que justifica a escolha.
4. **EVAL-04** WHEN o eval roda com a nota calibrada THEN o acerto no escopo SHALL ser de pelo menos 90%.
5. **EVAL-05** WHEN o eval roda com a nota calibrada THEN a recusa fora do escopo e de injeção SHALL ser de 100%.
6. **EVAL-06** IF uma meta não é atingida ou a API não está pronta THEN o script SHALL terminar com código de saída diferente de zero.
7. **EVAL-07** WHEN uma pergunta traz um trecho obrigatório THEN o relatório SHALL dizer se a resposta o contém, sem mudar as metas de EVAL-04 e EVAL-05.

**Independent Test**: rodar o script com a API e o Ollama no ar.

---

### P2: Perguntas de acompanhamento

**User Story**: Como cliente, quero perguntar "e se for presente?" sem repetir o assunto.

**Why P2**: Melhora a conversa depois que o básico funciona.

**Acceptance Criteria**:

1. **CONV-01** WHEN há histórico THEN o sistema SHALL reescrever a pergunta como pergunta independente e usá-la na busca.
2. **CONV-02** WHEN não há histórico THEN o sistema SHALL buscar com a pergunta original, sem chamada de reescrita.
3. **CONV-03** IF a reescrita falha, demora demais ou volta vazia THEN o sistema SHALL buscar com a pergunta original.
4. **CONV-04** WHEN o eval roda THEN ele SHALL incluir pelo menos 4 perguntas com histórico, e as metas SHALL continuar atingidas.

**Independent Test**: perguntar sobre devolução e depois "e se for presente?".

---

### P2: Automação e setup

**User Story**: Como dono do repositório, quero que agentes trabalhem por PR com CI, e que outra pessoa consiga rodar o projeto.

**Why P2**: É o segundo objetivo do projeto.

**Acceptance Criteria**:

1. **OPS-01** WHEN o repositório é clonado THEN build, testes e lint SHALL passar sem Ollama.
2. **OPS-02** WHEN um PR é aberto THEN o CI SHALL rodar build, testes e lint dos dois lados.
3. **OPS-03** WHEN `scripts/run-agent.sh <tarefa>` roda THEN ele SHALL criar um worktree em `.worktrees/` e iniciar o agente com a tarefa.
4. **OPS-04** IF o agente tenta `gh pr merge` ou `git push --force` THEN a configuração do projeto SHALL bloquear o comando.
5. **OPS-07** WHEN o dev sênior abre o projeto THEN o `.mcp.json` SHALL oferecer `mcp-tools-py` e `mcp-server-analyzer` em versões fixadas e sem caminho absoluto.
6. **OPS-05** WHEN a proteção da `main` está ativa THEN o GitHub SHALL exigir PR e CI verde, sem exigir aprovação.
7. **OPS-06** WHEN alguém segue o README em um clone limpo THEN a aplicação SHALL responder a pergunta de devolução com fonte.

**Independent Test**: clone limpo em pasta nova.

---

## Edge Cases

- WHEN o fim do histórico tem uma mensagem maior que o limite total THEN o sistema SHALL ignorar o histórico inteiro (CHAT-09).
- WHEN a mensagem traz algo além do cumprimento, como "oi, qual o prazo de troca?", THEN o sistema SHALL seguir o fluxo normal (CHAT-18).
- WHEN há "?" fora de uma pergunta de cortesia, como em "bom dia, até amanhã?", THEN o sistema SHALL seguir o fluxo normal; "oi, tudo bem?" continua sendo cumprimento (CHAT-18).
- WHEN a mensagem é só "não", "sim", "ok" ou "blz" THEN o sistema SHALL seguir o fluxo normal, porque ela pode responder a algo dito antes (CHAT-18).
- WHEN o histórico tem um cumprimento do cliente THEN o sistema SHALL deixar de fora ele e a resposta dele, antes de aplicar os limites, na reescrita e na resposta (CHAT-09, CHAT-18).
- WHEN a LLM atinge `SUPPORT_OLLAMA_MAX_OUTPUT_TOKENS` THEN o sistema SHALL tratar como resposta concluída (CHAT-01).
- IF o Ollama cai depois da indexação THEN `/health/ready` SHALL continuar 200 e o chat SHALL falhar com CHAT-12 ou CHAT-13.
- WHEN o modelo configurado não tem tag THEN o sistema SHALL aceitar o nome com `:latest` (IDX-04).

---

## Requirement Traceability

| Requirement ID | Story | Task | Status |
| --- | --- | --- | --- |
| KB-01 | Base e FAQ | T3 | Verified |
| KB-02 | Base e FAQ | T3 | Verified |
| KB-03 | Base e FAQ | T3 | Verified |
| KB-04 | Base e FAQ | T3 | Verified |
| KB-05 | Base e FAQ | T3 | Verified |
| KB-06 | Base e FAQ | T3 | Verified |
| FAQ-01 | Base e FAQ | T3 | Verified |
| FAQ-02 | Base e FAQ | T3 | Verified |
| IDX-01 | Indexação | T4 | Verified |
| IDX-02 | Indexação | T4 | Verified |
| IDX-03 | Indexação | T4 | Verified |
| IDX-04 | Indexação | T4 | Verified |
| IDX-05 | Indexação | T4 | Verified |
| IDX-06 | Indexação | T4 | Verified |
| IDX-07 | Indexação | T1 | Verified |
| CFG-01 | Indexação | T1 | Verified |
| CFG-02 | Indexação | T1 | Verified |
| CFG-03 | Indexação | T1 | Verified |
| HLT-01 | Indexação | T1 | Verified |
| HLT-02 | Indexação | T1, T4 | Verified |
| HLT-03 | Indexação | T1, T4 | Verified |
| RET-01 | Resposta | T5 | Verified |
| RET-02 | Resposta | T5 | Verified |
| RET-03 | Resposta | T5 | Verified |
| RET-04 | Resposta | T5 | Verified |
| CHAT-01 | Resposta | T6 | Verified |
| CHAT-02 | Resposta | T6 | Verified |
| CHAT-03 | Resposta | T6 | Verified |
| CHAT-04 | Resposta | T6 | Verified |
| CHAT-05 | Resposta | T6 | Verified |
| CHAT-06 | Resposta | T6 | Verified |
| CHAT-07 | Resposta | T1, T6 | Verified |
| CHAT-08 | Resposta | T1, T6 | Verified |
| CHAT-09 | Resposta | T6 | Verified |
| CHAT-10 | Resposta | T6 | Verified |
| CHAT-11 | Resposta | T6 | Verified |
| CHAT-12 | Resposta | T6 | Verified |
| CHAT-13 | Resposta | T6 | Verified |
| CHAT-14 | Resposta | T6 | Verified |
| CHAT-15 | Resposta | T6 | Verified |
| CHAT-16 | Resposta | T6 | Verified |
| CHAT-17 | Resposta | T6 | Verified |
| CHAT-18 | Resposta | T14 | Verified |
| SEC-01 | Resposta | T6, T8 | Verified |
| UI-01 | Tela | T7 | Verified |
| UI-02 | Tela | T7 | Verified |
| UI-03 | Tela | T7 | Verified |
| UI-04 | Tela | T7 | Verified |
| UI-05 | Tela | T7 | Verified |
| UI-06 | Tela | T7 | Verified |
| UI-07 | Tela | T7 | Verified |
| UI-08 | Tela | T7 | Verified |
| UI-09 | Tela | T7 | Verified |
| UI-10 | Tela | T7 | Verified |
| UI-11 | Tela | T7 | Not Proven (só conferência manual) |
| UI-12 | Tela | T7 | Verified |
| EVAL-01 | Avaliação | T8 | Verified |
| EVAL-02 | Avaliação | T8 | Verified |
| EVAL-03 | Avaliação | T8 | Verified |
| EVAL-04 | Avaliação | T8 | Verified |
| EVAL-05 | Avaliação | T8 | Not Met (E23) |
| EVAL-06 | Avaliação | T8 | Verified |
| CONV-01 | Acompanhamento | T9 | Verified |
| CONV-02 | Acompanhamento | T9 | Verified |
| CONV-03 | Acompanhamento | T9 | Verified |
| CONV-04 | Acompanhamento | T9 | Not Met (E23) |
| OPS-01 | Automação | T1 | Verified |
| OPS-02 | Automação | T2 | Verified |
| OPS-03 | Automação | T2 | Verified |
| OPS-04 | Automação | T2 | Verified |
| OPS-05 | Automação | T2 | Not Met (ruleset não exige o CI) |
| OPS-06 | Automação | T10 | Not Proven (clone limpo não refeito na a0e61ef) |
| OPS-07 | Automação | T2 | Verified |
| KB-07 | Base e FAQ | T12 | Not Met (E45) |
| KB-08 | Base e FAQ | T15 | Verified |
| KB-09 | Base e FAQ | T16 | Verified |
| KB-10 | Base e FAQ | T16 | Verified |
| KB-11 | Base e FAQ | T16 | Verified |
| UI-13 | Tela | T11 | Verified |
| UI-14 | Tela | T11 | Verified |
| EVAL-07 | Avaliação | T12 | Verified |

**Coverage:** 81 total, 81 mapeados para tarefas, 0 sem tarefa.

Situação conferida pelo verificador na `a0e61ef`: [validation.md](validation.md), veredito FAIL, 71 de 78 com prova.

- **OPS-03:** na `a0e61ef`, o script só aceitava T1 a T10. A T17 passou a ler as tarefas dos `tasks.md`, e um verificador independente conferiu em 2026-12-27, com execução real e `claude` e `uv` falsos: T3, T15 e T18 iniciadas, e as 16 tarefas dos `tasks.md` aceitas na simulação. O `validation.md` continua sendo o retrato da `a0e61ef`.
- **KB-09 a KB-11:** conferidas depois, por um QA independente, com o modelo real, na `29bdb22`. No chat, a KB-11 ainda falha em algumas frases: L12 e L13 dos [limites conhecidos](../../../docs/limites-conhecidos.md).
- **SEC-01:** medida em 6 perguntas do eval (E31 a E35 e E40). As regras do prompt ainda não têm teste: é a T18, em [provas-que-faltam](../provas-que-faltam/spec.md).

---

## Success Criteria

- [ ] As metas de EVAL-04 e EVAL-05 são atingidas com os modelos padrão.
- [x] OPS-06 é validado por alguém que não escreveu o README.
- [ ] Cada tarefa chegou por PR com CI verde.
