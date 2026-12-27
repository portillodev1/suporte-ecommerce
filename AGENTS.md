# Regras para agentes

## Antes de codar
- Leia o `PLANO.md` e a tarefa inteira no `TAREFAS.md`.
- Faça uma tarefa por vez, sem ampliar o escopo. Ideias extras vão na descrição do PR.

## Git
- Nunca faça commit direto na `main`. Use a branch `agent/<id>-<resumo>`.
- Commits pequenos, no padrão Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`).
- Abra um PR por tarefa. **Não faça merge**: quem revisa e faz o merge é o dono do repositório.
- Nunca use `push --force` nem reescreva histórico.

## Qualidade
- Toda mudança de comportamento vem com teste.
- Antes de abrir o PR, build, testes e lint precisam passar.
- Não apague, pule ou enfraqueça um teste para fazer passar.
- Após 3 tentativas sem sucesso, pare e descreva o bloqueio no PR (rascunho).

## Segurança
- Nenhum segredo no repositório.
- Nunca commite valores de variáveis de ambiente. O `.env` fica no `.gitignore`; o `.env.example` lista só os nomes, com valores vazios.
- Não instale ferramentas globais nem altere arquivos fora do repositório.
- Dependência nova precisa ser justificada no PR.

## Descrição do PR
O que mudou, como foi testado (comandos e resultado), o que ficou de fora e o que merece atenção na revisão.
