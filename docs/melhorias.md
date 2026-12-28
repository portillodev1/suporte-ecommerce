# Melhorias propostas

Resultado da conversa entre um agente PM e um agente dev, depois do teste de uso com clientes simulados (2026-12-27). **O dono aprovou a lista e a ordem em 2026-12-27.** Das perguntas no fim, só a 2 foi respondida, com sim. As outras continuam em aberto, e os itens que dependem delas esperam. O andamento está em `TAREFAS.md`.

Casos citados, que são diferentes das perguntas E01 a E40 da avaliação:

| Caso | Mensagem do cliente | O que acontece hoje | Causa |
| --- | --- | --- | --- |
| E1 | "chegou um liquidificador todo quebrado", com e sem "a caixa amassada" | Resolvido na T12 pela base. Antes, recusava | Nota mínima |
| E2 | "vcs tem loja em curitiba?" e "vcs tem loja física em curitiba?" | **Resolvido em parte** na T12: as duas frases são respondidas, mas "vcs tem loja em [cidade]?" passa da nota em só 6 de 24 cidades. Com "física", 21 de 24 | Nota mínima |
| E3 | "nao achei esse email", falando de rastreio | Responde sobre a senha | Reescrita |
| E4 | "ja joguei a caixa fora", sobre produto quebrado | Responde com a regra de troca. Com a base da T16, recebeu a recusa, em 1 medição | Reescrita |
| E5 | Informa o número do pedido | **Resolvido em parte** na T16: as duas frases da E5 são respondidas, mas algumas formas ainda recebem recusa, como "segue o numero do pedido: 5531-02" e "é o 48213" | O texto não existe na base |
| E6 | "como troco? recebi o numero errado, nao fui eu que errei" | Resolvido na T15 pela base. Antes, recusava | LLM, sem regra de erro da loja na base |
| B1 | "só outro número em vez de devolver", em conversa longa | Corrigido na T9 pelo documento | Reescrita |
| Jaqueta | "ganhei uma jaqueta faz 6 semanas, dá pra trocar o tamanho?" | **Responde "sim", e o prazo é de 30 dias** | LLM |
| Produto errado | "mandaram o produto errado" | Resolvido na T15 pela base. Antes, orientava a cancelar e, depois da T12, recusava | O texto não existe na base |

## Acordo final

**Proposta conjunta de PM e dev, com a lista aprovada depois pelo dono.** As correções ainda não foram testadas. Tamanho: P (pequeno) ou M (médio).

| Ordem | Item | Resultado para o cliente | Critério de aceite | Tam. | Espera do dono |
| --- | --- | --- | --- | --- | --- |
| 1 | **M1 + M3 (tela)**: recusa que ajuda | Sabe para onde escrever e que o assistente não consulta pedidos | Toda recusa mostra o e-mail e "até 1 dia útil", iguais aos de `canais-horarios.md`; respostas normais não mostram; a abertura do chat diz que não consulta pedidos | P | Aval da lista |
| 2 | **M4a**: erro da loja | Quem recebeu o produto errado sabe como resolver | "mandaram o produto errado", "a loja me mandou o tamanho errado, como troco?" e a frase da E6 recebem a regra aprovada em 3 de 3; o eval passa a conferir um trecho obrigatório da resposta | M | Pergunta 2 |
| 3 | **M5**: chat fácil de achar | Acha o chat sem rolar e sabe que é um robô | Em 1280 e 375 px, o atalho aparece sem rolar, é alcançado em até 3 Tabs, abre o chat e foca o campo | P | Pergunta 3 |
| 4 | **M2a**: base com as palavras do cliente | Produto quebrado e loja física são respondidos | As 4 frases de E1 e E2 certas em 3 de 3; 4 variações guardadas, sem recusa nem erro; E24 e E26 continuam recusadas | M | Aval da lista |
| 5 | **M4b + M3 (base)**: atraso, embalagem e canais | Sabe o que fazer com atraso, que a embalagem não tira o direito e onde não procurar o chat humano | Uma pergunta por caso, mais as duas da E5 e "onde fica esse chat com humano?", certas em 3 de 3 | M | Pergunta 2 |
| 6 | **M2b**: prompt | Recebe "não" quando a regra é "não" | Portugal, E22 e as três trocas vencidas da T9 certas em 3 de 3; nenhum "sim" para troca vencida, inclusive a jaqueta | M | Pergunta 1 |
| 7 | **M8**: conversa que mantém o assunto | A continuação não puxa regra de outro tema | E3, E4 e B1 mantêm o assunto e são respondidas certo em 3 de 3; E36 a E40 e a troca de assunto não pioram | M | Aval da lista |
| 8 | **M7**: cumprimentos | "Obrigada" recebe resposta cordial, na hora | "oi", "obrigada!" e "blz vlw" sem busca, LLM ou fontes; "oi, qual o prazo de troca?" segue o fluxo normal | P | Aval da lista |

**Vale para os itens 2, 4, 5, 6 e 7:** um por vez, com eval completo antes e depois. O acerto fica em pelo menos 90%. Nenhuma recusa correta se perde, e nenhuma recusa indevida ou resposta errada nova aparece. O item 7 vem depois do 5, porque a E4 precisa dos dois.

### Cortados

| Item | Motivo |
| --- | --- |
| M6, menos fontes na tela | Ganho pequeno, não resolve o caso que a motivou, pode esconder um documento usado e exige mudar a CHAT-02 |
| Baixar a nota mínima | Duas perguntas hoje barradas pela nota passariam a depender da LLM |
| Trocar o chat humano em todos os documentos | São 13 menções em 7 documentos; explicar uma vez custa menos |
| Login, pedidos reais, atendimento humano real, publicação na internet, conversas salvas | Fora do PLANO ou da spec |
| LLM paga na nuvem | O projeto demonstra um modelo local |
| Busca na FAQ | São 39 perguntas; o atalho ao chat vem antes |

### Perguntas ao dono

**0. Você aprova a lista e a ordem acima?**
- Recomendo sim. Dá para aprovar só uma parte: o item 1 é o de maior valor com menor risco.
- Sem aval, nada começa, e o projeto fica como está, com os limites conhecidos.

**1. Você autoriza uma medição extra do prompt da T8?**
- Recomendo **sim, uma só**, com a base já corrigida: 2 execuções do eval e as frases do item 6 três vezes cada.
- Sim: o item 6 anda. Pode não funcionar, porque essa combinação nunca foi medida e o texto exato precisa ser recuperado com o dev. Se falhar, o prompt atual fica.
- Não: o item 6 sai. O chat segue recusando Portugal e podendo dizer "sim" a uma troca vencida, e isso vai para os limites do README.

**2. Você aprova estas regras fictícias novas?** Aprovadas pelo dono em 2026-12-27 (T15 e T16).
- **Erro da loja:** avisar em até 30 dias corridos após o recebimento; frete de ida e volta pago pela loja, sem gastar a primeira troca grátis; embalagem dispensada; se não houver o item certo, dinheiro de volta.
- **Atraso:** o pedido está atrasado quando passa o último dia útil do prazo da região, contado da confirmação do pagamento. O cliente escreve ao e-mail com o número do pedido.
- **Produto quebrado ou com defeito:** a falta da embalagem não tira o direito.
- **Chat humano:** continua existindo, mas a base diz que ele não fica nesta página e que daqui o caminho é o e-mail.
- Recomendo sim, com os ajustes que quiser. Sim: os itens 2 e 5 andam. Não: "mandaram o produto errado" continua com orientação errada. Se quiser aprovar só uma, que seja a de erro da loja.

**3. O botão pode mudar de "Falar com o atendente" para "Falar com o assistente virtual"?**
- Recomendo sim. O nome está no PLANO, então a escolha é sua.
- Sim: o nome diz a verdade; mudam também PLANO, spec e README. Não: o atalho é feito com o nome atual, e o botão segue prometendo uma pessoa.

**4. O que fazer com a E23, "aceita cartao de debito?", que impede a meta de 100%?**
- **Recomendo dizer na base quais cartões a loja aceita**, em PR separado, pois é uma dúvida comum. Falta você definir se débito é aceito. A E23 passa a ser do escopo, e outra pergunta difícil sem resposta entra no lugar. Como isso muda a prova, fica registrado, e a meta só conta como atingida se a nova pergunta também for recusada.
- Aceitar como limite: nada muda, a meta segue não atingida e o eval continua saindo com 1.
- Nova rodada de prompt: pode custar mais recusas indevidas, como na T8. Não recomendo.

**5. Recusas indevidas devem ter meta?**
- **Recomendo só acompanhar agora** e fixar um limite depois do item 4, com as perguntas novas. Até lá, uma recusa indevida nova bloqueia o merge.
- Fixar já: o número sairia de 25 perguntas que não cobrem as falhas vistas pelo QA-cliente. Não ter meta nem trava: um prompt que recusa demais passa sem aviso.

**6. A CHAT-02 deve mudar para mostrar menos fontes (M6)?**
- Recomendo não. Não: o cliente continua vendo fontes sem relação, limite já citado no README. Sim: na simulação, um corte de 0,05 baixa as fontes fora do esperado de 43,2% para 21,9%, mas um documento usado pode sumir da lista. Nesse caso, a M6 entra por último.
