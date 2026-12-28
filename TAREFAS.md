# Tarefas (executar em ordem)

Caixa marcada: a entrega está na `main`. Critério que ficou sem cumprir está escrito na própria linha. O detalhe de cada tarefa fica no `tasks.md` da feature, em `.specs/features/`.

## Antes (você)
- [x] `git config --global user.name` e `user.email`
- [x] Abrir o Ollama e rodar `ollama pull bge-m3`
- [x] Criar o repositório no GitHub

## Fundação (fazer com você acompanhando)
- [x] **T1 Esqueleto:** estrutura de pastas, API, front vazio, um teste em cada lado, cópia dos arquivos desta pasta. Aceite: build e testes passam localmente.
- [x] **T2 Automação:** CI, `.claude/settings.json`, `.mcp.json`, `scripts/run-agent.sh`, ruleset da `main`. Aceite: um PR de teste roda o CI e o agente não consegue fazer merge. Falta exigir os checks `backend` e `frontend` no ruleset, o que espera o dono.

## Autônomas
- [x] **T3 Base de conhecimento:** documentos da loja. Aceite: todos os temas do plano, cabeçalho válido, sem contradições.
- [x] **T4 Indexação:** worker de embeddings. Aceite: testes com fake; 503 antes de pronto; erro claro sem Ollama.
- [x] **T5 Busca:** top 4 com nota mínima. Aceite: testes de relevante e fora do escopo.
- [x] **T6 Chat:** `/api/chat` com SSE e fontes. Aceite: testes de API; sem contexto, a LLM não é chamada.
- [x] **T7 Tela de suporte:** FAQ e chatbot. Aceite: testes de componente; estados de carregando e erro.
- [x] **T8 Avaliação:** `eval/perguntas.json` e script com relatório. Aceite: nota mínima calibrada e metas do plano atingidas. **Meta de recusa não atingida:** 93,3% contra 100%, pela E23.
- [x] **T9 Conversa:** reescrever perguntas de acompanhamento usando o histórico. Aceite: casos novos no eval.
- [x] **T10 README:** setup testado a partir de um clone limpo.

## Melhorias (lista aprovada pelo dono em 2026-12-27, ver `docs/melhorias.md`)
- [x] **T11 Recusa com contato (M1 e tela da M3):** a recusa mostra o e-mail e o prazo de resposta, e a abertura do chat diz que ele não consulta pedidos. Aceite: UI-13 e UI-14 com testes.
- [x] **T12 Base com as palavras do cliente (M2a):** produto quebrado e loja física são respondidos. Aceite: EVAL-07 e KB-07; as 4 frases de E1 e E2 certas em 3 de 3. **KB-07 em parte:** "vcs tem loja em X?" falha em 18 de 24 cidades.
- [ ] **T13 Conversa que mantém o assunto (M8):** depende da M4b (T16), por causa da E4. Ganha feature própria; falta especificar.
- [x] **T14 Cumprimentos (M7):** "oi", "obrigada" e "valeu" recebem resposta cordial, sem busca nem LLM.
- [x] **T15 Erro da loja (M4a):** quem recebeu o produto, o tamanho ou a cor errados sabe como resolver. Aceite: KB-08, com as 3 frases certas em 3 de 3.
- [x] **T16 Atraso, embalagem e canais (M4b e base da M3):** aceite: KB-09 a KB-11, com as frases da tarefa certas em 3 de 3. **Uma recusa nova:** "segue o numero do pedido: 5531-02".

## Processo
- [x] **T17 Specs e harness em ordem:** ADRs, regras, sensores e retomada de sessão. Aceite: `node scripts/harness.mjs` e os validadores de spec e tarefas da skill `tlc-spec-driven` sem erro. Não muda o produto, por isso não tem feature.
- [ ] **T18 Provas que faltam:** testes para as regras do prompt, o motivo do 503, a prontidão depois da queda do Ollama, e o teclado e o foco. Só especificada, em `.specs/features/provas-que-faltam/`. Aceite: PROVA-01 a PROVA-08.

As melhorias M2b e M5 esperam decisões do dono e ainda não têm tarefa.
