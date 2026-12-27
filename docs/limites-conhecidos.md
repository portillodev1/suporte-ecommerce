# Limites conhecidos

O que está errado, incompleto ou sem resposta. Saiu do Handoff do `STATE.md`, para não se perder a cada sessão. Cada linha é uma issue proposta: o dono ainda não autorizou criá-las no GitHub. Prioridade é proposta do agente.

Achou um limite novo? Acrescente aqui, com a evidência. Resolveu? Tire a linha no mesmo PR.

## Respostas do chat

| ID | Limite | Evidência | Prioridade | Espera |
| --- | --- | --- | --- | --- |
| L01 | "aceita cartao de debito?" (E23) é respondida em vez de recusada. A recusa fica em 93,3%, e a meta é 100%: EVAL-05 e CONV-04 sem cumprir | 14 de 15 no eval | Alta | Dono, pergunta 4 |
| L02 | Troca de tamanho pedida com 6 semanas recebe "sim", e o prazo é de 30 dias. O eval não percebe | Caso da jaqueta em [melhorias](melhorias.md) | Alta | Dono, pergunta 1 |
| L03 | Quem pergunta depois do prazo, em semanas ou meses, recebe "não encontrei" em vez de "o prazo passou". O mesmo na E22 e em "vocês entregam em Portugal?" | 3 tentativas pelo documento falharam; a causa provável é a regra de recusa do prompt | Média | Dono, pergunta 1 |
| L04 | "vcs tem loja em X?" é recusada: KB-07 em parte (E45) | 18 de 24 cidades; nota 0,421 na E45. Ideia: trocar "vcs" por "vocês" antes da busca, e definir na spec quais frases precisam passar | Média | - |
| L05 | A continuação da conversa perde o assunto (E3, E4 e B1). "ja joguei a caixa fora", sobre produto quebrado, ainda recebe a exigência da embalagem | [melhorias](melhorias.md), item 7 (T13) | Média | T16 |
| L06 | "pedi M e vcs mandaram GG", sem dizer o produto, é recusada | Nota 0,397, abaixo de 0,43 | Baixa | - |
| L07 | Pedido atrasado com pedido de dinheiro de volta é recusado, sem indicar o e-mail | "passou do prazo de entrega e ngm me fala nada, quero meu dinheiro de volta!!" | Média | T16 |
| L08 | Três cumprimentos seguidos fazem o chat perder o assunto: a tela só envia as 3 últimas trocas | QA da T14 | Baixa | - |
| L09 | A lista de cumprimentos ignora emoji negativo ("valeu 😡") e aceita "bom dia, até amanhã" sem "?". "oi, é gente?" recebe a recusa, sem dizer que é um assistente virtual | [AD-024](adr/AD-024-resposta-fixa-a-cumprimentos.md) | Baixa | - |
| L10 | A tela lista fontes sem relação com a resposta | 44,3% fora do esperado no eval | Baixa | Dono, pergunta 6 |

## Da T16, que ainda não está na `main`

Medidos na branch `agent/t16-atraso-embalagem-canais` (PR #19, rascunho).

| ID | Limite | Evidência | Prioridade | Espera |
| --- | --- | --- | --- | --- |
| L11 | Sobre produto quebrado, o chat afirma que o cliente jogou a embalagem fora, sem ele ter dito | 19 de 40 respostas. A 4ª tentativa zerou isso, mas a promessa de "troca ou reparo", que a base não faz, subiu de 2 para 12 em 40. O dono autorizou a 5ª e última tentativa | Média | T16 |
| L12 | Quem procura o chat humano nem sempre ouve que ele não fica na página | 3 de 5 frases do QA | Média | T16 |
| L13 | O número do pedido é recusado em algumas formas: "segue o numero do pedido: 5531-02", "é o 48213" e o número sozinho | QA da T16. Nenhuma resposta inventa dado de pedido | Média | T16 |

## Base e avaliação

| ID | Limite | Evidência | Prioridade | Espera |
| --- | --- | --- | --- | --- |
| L14 | O eval confere só um trecho obrigatório da resposta, e não em todas as perguntas | 26 de 49 perguntas | Média | - |
| L15 | Nenhuma pergunta do eval falha sem a reescrita: faltam "E se for no cartão?" e "e pro Norte?" | E36 a E38 passam mesmo sem ela | Baixa | - |
| L16 | A regra de erro da loja está em `devolucao.md` e em `troca.md`: quem muda uma precisa mudar a outra | Quem fala em "devolver" quase não recebe a seção de troca (5 de 24 frases) | Baixa | - |
| L17 | A E02 passa na busca com pouca folga: cada seção nova pede medir de novo | T15 | Baixa | - |
| L18 | Recusa indevida não tem meta: um prompt que recusa demais passaria sem aviso | 1 de 33 na última medição (E45) | Média | Dono, pergunta 5 |

## Tela, automação e código

| ID | Limite | Evidência | Prioridade | Espera |
| --- | --- | --- | --- | --- |
| L19 | O chat fica no fim da página, e o botão "Falar com o atendente" abre um robô (M5) | 4,4 telas no desktop e 6,6 no celular | Média | Dono, pergunta 3 |
| L20 | Se a API cai no meio da resposta, o erro só aparece depois de cerca de 45 s: o proxy do `ng serve` não repassa o corte | QA real: 45,0 s. Sem o proxy, o erro é imediato | Baixa | - |
| L21 | Ao digitar sem pausa e apertar Enter, o texto pode ficar no campo e se juntar à próxima mensagem | 7 de 10 no código anterior à T11; intermitente | Baixa | - |
| L22 | Os checks `backend` e `frontend` não são exigidos no ruleset: um PR com CI vermelho pode receber merge (OPS-05) | Ruleset da `main` | Alta | Dono |
| L23 | O `orjson` está excluído por falhas sem correção: rever quando sair versão nova | PYSEC-2026-4403 a 4406 | Baixa | Versão nova |
| L24 | `retrieval.rewriter` importa `chat.history`, e `chat` importa `retrieval`: dependência circular entre módulos | Exceção declarada em `backend/tests/test_architecture.py` | Baixa | - |
| L25 | Nada foi testado em Safari, Firefox, celular físico ou leitor de tela real, nem com várias pessoas ao mesmo tempo | Relatórios de QA | Média | - |
| L26 | O harness tem lacunas próprias | [HARNESS](../HARNESS.md#5-lacunas), seção Lacunas | Média | - |
| L27 | Regras sem teste que as proteja: recusa e segurança do prompt, motivo do 503 do chat, prontidão depois que o Ollama cai, teclado e foco | 6 de 37 mutantes do verificador sobreviveram (B07, B23, B24, B25, F08 e F09). Tarefa T18, em [provas-que-faltam](../.specs/features/provas-que-faltam/spec.md) | Alta | - |
| L28 | O clone limpo com o modelo real não foi refeito na versão final, e o resultado não está no repositório (OPS-06) | QA manual em `bc5cb35`; precisa do Ollama | Média | - |
| L29 | Critérios que não dizem o que basta: KB-07 (quais frases), SEC-01 (quais tentativas), UI-11 (medida do foco), OPS-03 (quais tarefas), OPS-06 (quem prova e onde registra) | [validation.md](../.specs/features/suporte-rag/validation.md), lacunas de precisão | Média | Dono, para mudar critério |

## Esperam o dono

- **Perguntas 1, 3, 4, 5 e 6** de [melhorias](melhorias.md#perguntas-ao-dono). A pergunta 1 é a medição, uma única vez, do prompt da primeira tentativa da T8 com a nota 0,43.
- **Regras da loja que a base não diz:** o que vale para quantidade errada ("comprei 4 copos e só veio 2"); em quanto tempo a loja resolve um erro dela; o que acontece com quem avisa depois de 30 dias; o que a loja faz depois do e-mail sobre atraso; onde fica o chat com atendentes humanos.
- **GitHub:** exigir os checks no ruleset (L22), criar as issues desta lista e decidir se os PRs ficam com a correção automática (Auto-fix).

## Limites aceitos

O QA-cliente aprovou o projeto **só como demonstração**. Para clientes reais, reprovaria até corrigir as recusas indevidas e os textos que prometem atendente. Os limites de uso estão no [README](../README.md#limites-conhecidos).
