# Tarefas (executar em ordem)

## Antes (você)
- [ ] `git config --global user.name` e `user.email`
- [ ] Abrir o Ollama e rodar `ollama pull bge-m3`
- [ ] Criar o repositório no GitHub

## Fundação (fazer com você acompanhando)
- [ ] **T1 Esqueleto:** estrutura de pastas, API, front vazio, um teste em cada lado, cópia dos arquivos desta pasta. Aceite: build e testes passam localmente.
- [ ] **T2 Automação:** CI, `.claude/settings.json`, `.mcp.json`, `scripts/run-agent.sh`, ruleset da `main`. Aceite: um PR de teste roda o CI e o agente não consegue fazer merge.

## Autônomas
- [ ] **T3 Base de conhecimento:** documentos da loja. Aceite: todos os temas do plano, cabeçalho válido, sem contradições.
- [ ] **T4 Indexação:** worker de embeddings. Aceite: testes com fake; 503 antes de pronto; erro claro sem Ollama.
- [ ] **T5 Busca:** top 4 com nota mínima. Aceite: testes de relevante e fora do escopo.
- [ ] **T6 Chat:** `/api/chat` com SSE e fontes. Aceite: testes de API; sem contexto, a LLM não é chamada.
- [ ] **T7 Tela de suporte:** FAQ e chatbot. Aceite: testes de componente; estados de carregando e erro.
- [ ] **T8 Avaliação:** `eval/perguntas.json` e script com relatório. Aceite: nota mínima calibrada e metas do plano atingidas.
- [ ] **T9 Conversa:** reescrever perguntas de acompanhamento usando o histórico. Aceite: casos novos no eval.
- [ ] **T10 README:** setup testado a partir de um clone limpo.
