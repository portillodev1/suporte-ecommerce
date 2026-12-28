# Commits e PR

Para a entrega. O dono lê o PR para decidir o merge: escreva para quem não acompanhou o trabalho.

## Commits e branch

- Nunca faça commit direto na `main`. Use a branch `agent/<id>-<resumo>`, no worktree `.worktrees/<id>`.
- Commits pequenos, no padrão Conventional Commits, em inglês: `fix(chat): keep the partial answer on error`. Sem ponto final e com até 72 caracteres.
- A base do PR é a `main`, ou a branch anterior enquanto ela não tiver merge. Depois de cada merge, integre a `main` com `git merge`.
- Nunca use `push --force` nem reescreva histórico. Não envie nada às branches T2 a T5 (AD-021).
- Nenhum segredo e nenhum valor de variável de ambiente no diff. Confira antes do push.

## Antes de abrir

1. `scripts/check.sh all` passa e a árvore está limpa.
2. O diff só tem o que a tarefa pede. Ideias extras vão na descrição do PR.
3. Quem não implementou revisou: QA e dev sênior (AD-003).
4. Um PR por tarefa. Commit não precisa de confirmação (AD-001). **O merge é só do dono.**

## Descrição

Use o modelo `.github/pull_request_template.md`. O dono exige detalhe: "foi testado" não basta.

| Seção | Precisa ter |
| --- | --- |
| Resumo | O que muda para quem usa, em 1 a 3 frases. Critério não atingido aparece aqui, não no fim |
| O que mudou | Comportamento, e depois os arquivos principais |
| Como foi testado | Cada comando com o resultado e as contagens por suíte; cada cenário manual com a entrada e o que aconteceu; quem testou |
| Validações e resultados | Números de antes e depois; perguntas do eval; mutações aplicadas e detectadas |
| Não testado | O que ficou sem teste, e por quê |
| Ficou de fora e limites | Ligação para a issue ou para `docs/limites-conhecidos.md` |
| Atenção na revisão | Decisão tomada, risco, dependência nova e justificativa, ordem do merge |

- Só escreva número que você mediu, com a versão medida. Se mudou o código depois, diga ou meça de novo.
- Resultado parcial é parcial: "18 de 24 falham", não "resolvido".
- Bloqueado após 3 tentativas: abra como rascunho e descreva o que tentou. Pronto para revisão: tire do rascunho.
- Se o texto citar comandos de merge, escreva em um arquivo e use `gh pr create --body-file`: o bloqueio de permissões compara o texto do comando.
