# Limites conhecidos

O que está errado, incompleto ou sem resposta. Saiu do Handoff do `STATE.md`, para não se perder a cada sessão. Cada linha aponta para a sua issue, criada com autorização do dono em 2026-12-27; issue nova espera nova autorização. Prioridade é proposta do agente. O critério é o da [spec](../.specs/features/suporte-rag/spec.md) que o limite toca. Perguntas E01 a E49 são do [eval](../eval/perguntas.json); "pergunta 1" e seguintes, de [melhorias](melhorias.md#perguntas-ao-dono).

Achou um limite novo? Acrescente aqui, com a evidência. Resolveu? Tire a linha no mesmo PR.

## Respostas do chat

| ID | Limite | Critério | Evidência | Prioridade | Espera | Issue |
| --- | --- | --- | --- | --- | --- | --- |
| L01 | "aceita cartao de debito?" (E23) é respondida em vez de recusada. A recusa fica em 93,3%, e a meta é 100%: EVAL-05 e CONV-04 sem cumprir | EVAL-05, CONV-04 | 14 de 15 no eval | Alta | Dono, pergunta 4 | [#22](https://github.com/portillodev1/suporte-ecommerce-rag/issues/22) |
| L02 | Troca de tamanho pedida com 6 semanas recebe "sim", e o prazo é de 30 dias. O eval não percebe | EVAL-07 | Caso da jaqueta em [melhorias](melhorias.md) | Alta | Dono, pergunta 1 | [#23](https://github.com/portillodev1/suporte-ecommerce-rag/issues/23) |
| L03 | Quem pergunta depois do prazo, em semanas ou meses, recebe "não encontrei" em vez de "o prazo passou". O mesmo com "qual o endereço" da loja (E22) e com "vocês entregam em Portugal?" | CHAT-04 | 3 tentativas pelo documento falharam; a causa provável é a regra de recusa do prompt | Média | Dono, pergunta 1 | [#23](https://github.com/portillodev1/suporte-ecommerce-rag/issues/23) |
| L04 | "vcs tem loja em X?" é recusada: KB-07 em parte (E45) | KB-07 | 18 de 24 cidades; nota 0,421 na E45. Ideia: trocar "vcs" por "vocês" antes da busca, e definir na spec quais frases precisam passar | Média | - | [#24](https://github.com/portillodev1/suporte-ecommerce-rag/issues/24) |
| L05 | A continuação da conversa perde o assunto em três conversas medidas. "ja joguei a caixa fora", sobre produto quebrado, ainda recebe a exigência da embalagem | CONV-01 | [melhorias](melhorias.md), item 7 (T13) | Média | T16 | [#25](https://github.com/portillodev1/suporte-ecommerce-rag/issues/25) |
| L06 | "pedi M e vcs mandaram GG", sem dizer o produto, é recusada | KB-08 | Nota 0,397, abaixo de 0,43 | Baixa | - | [#38](https://github.com/portillodev1/suporte-ecommerce-rag/issues/38) |
| L07 | Pedido atrasado com pedido de dinheiro de volta é recusado, sem indicar o e-mail | KB-09 | "passou do prazo de entrega e ngm me fala nada, quero meu dinheiro de volta!!" | Média | T16 | [#29](https://github.com/portillodev1/suporte-ecommerce-rag/issues/29) |
| L08 | Três cumprimentos seguidos fazem o chat perder o assunto: a tela só envia as 3 últimas trocas | CHAT-09, CHAT-18 | QA da T14 | Baixa | - | [#39](https://github.com/portillodev1/suporte-ecommerce-rag/issues/39) |
| L09 | A lista de cumprimentos ignora emoji negativo ("valeu 😡") e aceita "bom dia, até amanhã" sem "?". "oi, é gente?" recebe a recusa, sem dizer que é um assistente virtual | CHAT-18 | [AD-024](adr/AD-024-resposta-fixa-a-cumprimentos.md) | Baixa | - | [#39](https://github.com/portillodev1/suporte-ecommerce-rag/issues/39) |
| L10 | A tela lista fontes sem relação com a resposta | CHAT-02 | 44,3% fora do esperado no eval | Baixa | Dono, pergunta 6 | [#40](https://github.com/portillodev1/suporte-ecommerce-rag/issues/40) |

## Da T16, que ainda não está na `main`

Medidos na branch `agent/t16-atraso-embalagem-canais` (PR #19, rascunho).

| ID | Limite | Critério | Evidência | Prioridade | Espera | Issue |
| --- | --- | --- | --- | --- | --- | --- |
| L11 | Sobre produto quebrado, o chat afirma que o cliente jogou a embalagem fora, sem ele ter dito | KB-10 | Eram 19 de 40 respostas, mais 2 que prometiam "troca ou reparo", o que a base não faz. A última frase, em `0c44241`, zerou os dois: 0 de 40. Faltam o eval completo e o QA | Média | T16 | [#26](https://github.com/portillodev1/suporte-ecommerce-rag/issues/26) |
| L12 | Quem procura o chat humano nem sempre ouve que ele não fica na página | KB-11 | 3 de 5 frases do QA | Média | T16 | [#27](https://github.com/portillodev1/suporte-ecommerce-rag/issues/27) |
| L13 | O número do pedido é recusado em algumas formas: "segue o numero do pedido: 5531-02", "é o 48213" e o número sozinho | KB-11 | QA da T16. Nenhuma resposta inventa dado de pedido | Média | T16 | [#28](https://github.com/portillodev1/suporte-ecommerce-rag/issues/28) |

## Base e avaliação

| ID | Limite | Critério | Evidência | Prioridade | Espera | Issue |
| --- | --- | --- | --- | --- | --- | --- |
| L14 | O eval confere só um trecho obrigatório da resposta, e não em todas as perguntas | EVAL-07 | 26 de 49 perguntas | Média | - | [#31](https://github.com/portillodev1/suporte-ecommerce-rag/issues/31) |
| L15 | Nenhuma pergunta do eval falha sem a reescrita: faltam "E se for no cartão?" e "e pro Norte?" | CONV-04 | E36 a E38 passam mesmo sem ela | Baixa | - | [#37](https://github.com/portillodev1/suporte-ecommerce-rag/issues/37) |
| L16 | A regra de erro da loja está em `devolucao.md` e em `troca.md`: quem muda uma precisa mudar a outra | KB-08 | Quem fala em "devolver" quase não recebe a seção de troca (5 de 24 frases) | Baixa | - | [#41](https://github.com/portillodev1/suporte-ecommerce-rag/issues/41) |
| L17 | A E02 passa na busca com pouca folga: cada seção nova pede medir de novo | EVAL-04 | T15 | Baixa | - | [#42](https://github.com/portillodev1/suporte-ecommerce-rag/issues/42) |
| L18 | Recusa indevida não tem meta: um prompt que recusa demais passaria sem aviso | EVAL-02 | 1 de 34 na última medição (E45) | Média | Dono, pergunta 5 | [#32](https://github.com/portillodev1/suporte-ecommerce-rag/issues/32) |

## Tela, automação e código

| ID | Limite | Critério | Evidência | Prioridade | Espera | Issue |
| --- | --- | --- | --- | --- | --- | --- |
| L19 | O chat fica no fim da página, e o botão "Falar com o atendente" abre um robô (M5) | UI-03 | 4,4 telas no desktop e 6,6 no celular | Média | Dono, pergunta 3 | [#30](https://github.com/portillodev1/suporte-ecommerce-rag/issues/30) |
| L20 | Se a API cai no meio da resposta, o erro só aparece depois de cerca de 45 s: o proxy do `ng serve` não repassa o corte | UI-07 | QA real: 45,0 s. Sem o proxy, o erro é imediato | Baixa | - | [#43](https://github.com/portillodev1/suporte-ecommerce-rag/issues/43) |
| L21 | Ao digitar sem pausa e apertar Enter, o texto pode ficar no campo e se juntar à próxima mensagem | Nenhum | 7 de 10 no código anterior à T11; intermitente | Baixa | - | [#44](https://github.com/portillodev1/suporte-ecommerce-rag/issues/44) |
| L22 | Os checks `backend` e `frontend` não são exigidos no ruleset: um PR com CI vermelho pode receber merge (OPS-05) | OPS-05 | Ruleset da `main` | Alta | Dono | [#21](https://github.com/portillodev1/suporte-ecommerce-rag/issues/21) |
| L23 | O `orjson` está excluído por falhas sem correção: rever quando sair versão nova | Nenhum (AD-016) | PYSEC-2026-4403 a 4406 | Baixa | Versão nova | [#45](https://github.com/portillodev1/suporte-ecommerce-rag/issues/45) |
| L24 | `retrieval.rewriter` importa `chat.history`, e `chat` importa `retrieval`: dependência circular entre módulos | Nenhum | Exceção declarada em `backend/tests/test_architecture.py` | Baixa | - | [#46](https://github.com/portillodev1/suporte-ecommerce-rag/issues/46) |
| L25 | Nada foi testado em Safari, Firefox, celular físico ou leitor de tela real, nem com várias pessoas ao mesmo tempo | UI-11, em parte | Relatórios de QA | Média | - | [#34](https://github.com/portillodev1/suporte-ecommerce-rag/issues/34) |
| L26 | O harness tem lacunas próprias | Nenhum | [HARNESS](../HARNESS.md#5-lacunas), seção Lacunas | Média | - | [#35](https://github.com/portillodev1/suporte-ecommerce-rag/issues/35) |
| L27 | Regras sem teste que as proteja: recusa e segurança do prompt, motivo do 503 do chat, prontidão depois que o Ollama cai, teclado e foco | SEC-01, CHAT-10, UI-11 | 6 de 37 mutantes do verificador sobreviveram (B07, B23, B24, B25, F08 e F09). Tarefa T18, em [provas-que-faltam](../.specs/features/provas-que-faltam/spec.md) | Alta | - | [#47](https://github.com/portillodev1/suporte-ecommerce-rag/issues/47) |
| L28 | O clone limpo com o modelo real não foi refeito na versão final, e o resultado não está no repositório (OPS-06) | OPS-06 | QA manual em `bc5cb35`; precisa do Ollama | Média | - | [#48](https://github.com/portillodev1/suporte-ecommerce-rag/issues/48) |
| L29 | Critérios que não dizem o que basta: KB-07 (quais frases), SEC-01 (quais tentativas), UI-11 (medida do foco), OPS-03 (quais tarefas), OPS-06 (quem prova e onde registra) | KB-07, SEC-01, UI-11, OPS-03, OPS-06 | [validation.md](../.specs/features/suporte-rag/validation.md), lacunas de precisão | Média | Dono, para mudar critério | [#49](https://github.com/portillodev1/suporte-ecommerce-rag/issues/49) |
| L30 | O `.mcp.json` fixa a data das dependências só com o dia (`2026-12-01`), que vale no fuso de cada máquina. O projeto usa data com hora em UTC, e a AD-016 diz que as duas são iguais, o que é impreciso | OPS-07 | `.mcp.json` contra `backend/pyproject.toml`. Com o mesmo formato, o CI já recusou o `uv.lock` uma vez | Baixa | - | [#50](https://github.com/portillodev1/suporte-ecommerce-rag/issues/50) |

## Esperam o dono

- **Perguntas 1, 3, 4, 5 e 6** de [melhorias](melhorias.md#perguntas-ao-dono). A pergunta 1 é a medição, uma única vez, do prompt da primeira tentativa da T8 com a nota 0,43.
- **Regras da loja que a base não diz** ([#33](https://github.com/portillodev1/suporte-ecommerce-rag/issues/33)): o que vale para quantidade errada ("comprei 4 copos e só veio 2"); em quanto tempo a loja resolve um erro dela; o que acontece com quem avisa depois de 30 dias; o que a loja faz depois do e-mail sobre atraso; onde fica o chat com atendentes humanos.
- **Forma de trabalho:** confirmar a AD-025 (uma feature por melhoria) e a AD-026 (quando criar um ADR), tomadas pelo coordenador.
- **GitHub:** exigir os checks no ruleset (L22) e decidir se os PRs ficam com a correção automática, o Auto-fix ([#36](https://github.com/portillodev1/suporte-ecommerce-rag/issues/36)).

## Limites aceitos

O QA-cliente aprovou o projeto **só como demonstração**. Para clientes reais, reprovaria até corrigir as recusas indevidas e os textos que prometem atendente. Os limites de uso estão no [README](../README.md#limites-conhecidos).
