# Base de conhecimento e RAG

Para quem muda `knowledge-base/`, o prompt, a busca, a reescrita, a nota mínima ou o `eval/`.

## Antes

- Leia as decisões [AD-007](../docs/adr/AD-007-recusa-fixa.md), [AD-018](../docs/adr/AD-018-nota-minima.md) e [AD-020](../docs/adr/AD-020-reescrita-so-na-busca.md).
- Veja em [limites conhecidos](../docs/limites-conhecidos.md) se o caso já foi tentado. Repetir uma tentativa que falhou gasta uma das suas 3.
- Regra nova da loja é decisão do dono. Sem resposta dele, a base não diz nada.

## Base

- Cada fato está na [tabela de fatos](../.specs/features/suporte-rag/design.md#documentos-e-fatos-canônicos-kb-06) e em um teste que confere a seção. Mudou um, mudam os três.
- Escreva com as palavras do cliente, sem copiar a frase do eval.
- A regra de erro da loja está em `devolucao.md` e em `troca.md`: mude as duas (L16).
- O e-mail e o prazo de `canais-horarios.md` aparecem também na tela; `scripts/contact.test.mjs` confere.

## Medição

- **A pergunta entra no eval antes da correção**, em commit próprio, com trecho obrigatório da resposta quando houver valor ou prazo.
- Guarde variações da frase, escritas antes do ajuste, e meça uma vez só, no fim.
- **Pergunta que falha não é apagada, trocada nem facilitada**, e a meta não muda para passar (AD-019).
- Uma mudança por vez, com o eval completo antes e depois. São 3 tentativas de texto; depois, volte ao estado anterior e registre.
- Mudou a base ou o modelo de embedding? A nota mínima é medida de novo.

| Critério de aceite | Valor |
| --- | --- |
| Acerto (documento certo entre os 4 primeiros) | pelo menos 90% |
| Recusas corretas | nenhuma se perde; a meta é 100% |
| Recusa indevida ou resposta errada nova | nenhuma |

## Como rodar

- Com a API e o Ollama no ar: `node scripts/eval.mjs`. Só a busca, em segundos: acrescente `--retrieval-only`.
- **Só um agente por vez usa o Ollama.** A máquina não comporta duas cargas. Avise quem coordena antes e depois.
- Saída 1 é meta não atingida; hoje, isso acontece pela E23 (L01). Saída 2 é API indisponível.
- O modelo varia: repita cada frase 3 vezes e escreva "2 de 3", não "funciona".
- `eval/relatorio.md` é gerado pelo script. Não edite à mão.
