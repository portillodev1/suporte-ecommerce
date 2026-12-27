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
- **AD-018** Nota mínima 0,43. A regra de calibração mudou na T8, depois de ver os dados: entre as notas com 95% de acerto, vale a que mais recusa. Trocar o modelo de embedding ou editar a base exige medir de novo.
- **AD-019** A meta de recusa de 100% não foi mudada nem a pergunta que falha (E23, cartão de débito). A T8 usou as 3 tentativas do AGENTS.md, e o próximo passo é decisão do dono.
- **AD-020** Só a busca usa a pergunta reescrita. A LLM de resposta recebe a pergunta original e o histórico.
- **AD-021** Depois do merge dos PRs 2 a 6, as branches T2 a T5 foram reescritas no GitHub. Nada mais é enviado a elas. Correção de tarefa que já está na `main` ganha branch e PR próprios.
- **AD-022** O dono aprovou a lista de `docs/melhorias.md` em 2026-12-27. Só começam os itens que não dependem de outra decisão: M1, M2a, M7 e M8.
- **AD-023** O dono aprovou em 2026-12-27 as regras fictícias da pergunta 2 de `docs/melhorias.md`: erro da loja, atraso, embalagem e chat humano. Viraram KB-08 a KB-11, nas tarefas T15 e T16.

## Handoff
- **Feature**: `.specs/features/suporte-rag/` (spec, design com contratos, tasks).
- **Fase**: T1 a T7 na `main`. T8 a T10 prontas, com a meta de recusa não atingida pela E23 (cartão de débito). Melhorias: T11, T12, T14, T15 e T16 prontas; falta a T13.
- **PRs abertos**, todos com base `main`: #11 (T8), #12 (T9 e T10), #15 (T11) e o da T12. Merge nessa ordem. O #13 entrou na branch da T9, então a T10 chega à `main` pelo #12.
- **QA-cliente**: aprovado com ressalvas, como demonstração. Para clientes reais, reprovaria até corrigir as recusas e os textos que prometem atendente.
- **Próximo passo**: T13, que já tem as regras da T16 na base. O dono aprovou a lista de `docs/melhorias.md` e respondeu só a pergunta 2 (AD-023), o que liberou M4a (T15) e M4b (T16). As outras seguem abertas: a M2b espera a pergunta 1, e a M5, a 3.
- **Descrição de PR**: o dono pediu detalhe: comandos, cenários, números, quem testou, o que não foi testado e limites.
- **Leitura mínima para um dev**: a tarefa em `tasks.md`, os critérios citados e, no `design.md`, contratos, armadilhas e a seção do seu módulo.
- **Gate**: `scripts/check.sh all`, cerca de 20 s. O `pip-audit` precisa de rede.
- **Ambiente**: Ollama com `gemma4:12b` e `bge-m3`. Só um agente por vez usa o Ollama.
- **GitHub**: `portillodev1/suporte-ecommerce-rag`, público, autorizado pelo dono. O ruleset da `main` exige PR e bloqueia exclusão e force push.
- **Branches**: uma por tarefa, `agent/t<n>-...`, em `.worktrees/T<n>`. Base do PR: `main`, ou a branch anterior enquanto ela não tiver merge. Depois de cada merge do dono, integrar a `main` com `git merge`.
- **T6 sem a T8**: o chat responde pedidos mistos e às vezes cola a recusa numa resposta certa. O prompt da T8 corrige os dois.
- **Próxima versão das perguntas**: incluir "E se for no cartão?" e "e pro Norte?", que falham sem a reescrita. E36 a E38 passam mesmo sem ela.
- **Pendências**: `orjson` excluído por falhas sem correção (ver tabela de versões do design), rever quando sair versão nova. Troca pedida fora do prazo, em semanas ou meses, recebe "não encontrei" em vez de "o prazo passou": 3 tentativas pelo documento não resolveram, e a causa provável é a regra de recusa do prompt, como na E22 e em "vocês entregam em Portugal?".
- **T12, KB-07 em parte**: "vcs tem loja em X?" ainda é recusada em 18 de 24 cidades (E45). As 3 tentativas pelo texto acabaram; a causa é a abreviação "vcs", e trocá-la por "vocês" antes da busca é ideia para outra tarefa; detalhes no design, em "Calibração".
- **Respostas erradas conhecidas**: troca de tamanho com 6 semanas recebe "sim", e o eval não cobre esse erro: confere só um trecho obrigatório da resposta, em 31 das 54 perguntas.
- **T16, produto quebrado**: a quem não falou da embalagem, o chat afirma que ela foi descartada em 19 de 40 respostas (E41, E42 e 10 frases do QA). A orientação segue certa. Causa: "Já jogou fora a caixa ou a embalagem?" em `garantia-defeito.md`. O dono autorizou uma 4ª tentativa de texto, só nessa frase: "A falta da caixa ou da embalagem não tira o seu direito." Ela zerou a afirmação falsa (0 de 40), mas a promessa de "troca ou reparo", que a base não faz, subiu de 2 para 12 em 40. Pela regra combinada, de voltar se algo piorasse, o texto anterior ficou. Os dois textos estão em `88c7e03` (novo) e `99b6602` (volta). Escolher entre eles é decisão do dono.
- **T16, limites achados pelo QA**, sem mudança na base:
  - Quem procura um atendente nem sempre ouve que o chat não fica na página: 3 de 5 frases do QA, como "cade o chat com humano q vcs falam?", e "quero falar com uma pessoa de verdade, onde clico?". Nenhuma resposta diz que ele fica. A FAQ de `canais-horarios.md` não mudou para não aproximar E24 e E26 da nota mínima.
  - O número do pedido ainda é recusado em algumas formas: "segue o numero do pedido: 5531-02" (antes da T16, recebia o e-mail), "é o 48213" no meio da conversa e o número sozinho. Nenhuma resposta inventa dado de pedido.
  - Atraso com pedido de dinheiro de volta é recusado, sem a orientação do e-mail: "passou do prazo de entrega e ngm me fala nada, quero meu dinheiro de volta!!". É antigo.
  - Para a T13: "ja joguei a caixa fora", depois de falar de produto quebrado, ainda recebe a exigência da embalagem.
- **T15, item errado**: quem fala em "devolver" recebe `devolucao` na busca, e a seção de `troca` quase não aparece (5 de 24 frases). Por isso "Prazo e condições" de `devolucao.md` repete a regra: ao mudar uma, mude a outra. "pedi M e vcs mandaram GG", sem dizer o produto, ainda é recusada (0,397). A E02 depende de pouca folga na busca: meça de novo a cada seção nova.
- **Dúvidas abertas ao dono, sem urgência**, sobre o erro da loja: o que vale para quantidade errada ("comprei 4 copos e só veio 2"), em quanto tempo a loja resolve e o que acontece com quem avisa depois de 30 dias. Sobre o atraso, o que a loja faz depois do e-mail. Sobre o chat com atendentes humanos, onde ele fica. A base não diz nada sobre elas.
- **Esperam o dono**: as outras perguntas de `docs/melhorias.md`; medir uma vez o prompt da primeira tentativa da T8 com nota 0,43; exigir os checks `backend` e `frontend` no ruleset.
- **Bloqueios**: EVAL-05, pela E23.
