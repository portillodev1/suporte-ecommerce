# Permissões sugeridas para os agentes

O `.claude/settings.json` do repositório só bloqueia comandos. Liberar é decisão do dono: nenhum agente aplica esta lista (AD-011).

Sem liberações, o `claude -p` do `scripts/run-agent.sh` não tem quem responda aos pedidos de permissão. O que não estiver liberado é negado.

## Como aplicar

Revise a lista e copie para `.claude/settings.local.json`, na pasta principal do repositório. O arquivo está no `.gitignore`, e as sessões abertas em `.worktrees/` também o usam.

```json
{
  "permissions": {
    "allow": [
      "Edit(/**)",
      "Bash(scripts/check.sh *)",
      "Bash(uv sync --locked)",
      "Bash(uv run --directory backend pytest *)",
      "Bash(npm test *)",
      "Bash(npm run lint)",
      "Bash(npm run build)",
      "Bash(node --test 'scripts/*.test.mjs')",
      "Bash(git add *)",
      "Bash(git commit *)",
      "Bash(git push -u origin agent/*)",
      "Bash(gh pr create *)",
      "Bash(gh pr view *)",
      "Bash(gh pr checks *)"
    ]
  }
}
```

## MCPs de revisão

O `mcp-tools-py` precisa do `backend/.venv`. O `scripts/run-agent.sh` já o cria no worktree novo. Para abrir o `claude` à mão, rode antes, na raiz do checkout:

```bash
uv sync --locked --directory backend
```

Os dois MCPs do `.mcp.json` também pedem aprovação. Abra o `claude` na pasta do projeto e aprove quando ele perguntar.

## Cuidados

- Rodar testes executa código do repositório. Liberar `pytest`, `npm` ou `check.sh` equivale a deixar o agente executar o código que ele mesmo escreveu.
- `git push -u origin agent/*` também casa com `agent/x:main`. Quem impede esse push é a proteção da `main` no GitHub, quando estiver ativa.
- Não libere `Bash(git *)`, `Bash(gh *)`, `Bash(uv run *)` nem `Bash(npx *)`: são amplos demais.
- Não use `--dangerously-skip-permissions`.

## Limite dos bloqueios

Os bloqueios comparam o texto do comando. Eles são uma regra para o agente, não uma barreira de segurança.

**O que pegam:**

- `gh pr merge`, também com `-R` ou `--repo` antes de `merge`.
- `git push` com `--force`, `--force-with-lease`, `-f`, `-uf` ou `+branch`, antes ou depois do nome do remoto.
- `git -C <pasta> push` com as mesmas formas, menos `-uf` e `+branch` logo depois de `push`.

**O que não pegam:**

- Outras opções globais antes de `push`, como `git -c chave=valor push --force` e `git --no-pager push --force`.
- Outras combinações de letras, como `git push -vf`.
- Formas indiretas, como `gh api`, `sh -c '...'` e `/usr/bin/git push --force`.

**A proteção da `main` não cobre tudo.** Ela vale só para a `main`. As branches empilhadas `agent/*` continuam expostas a um push forçado que escape dos bloqueios, e um PR cuja base é outra branch `agent/*` pode receber merge sem passar por ela.

**Falso positivo:** `gh pr create --body "..."` é bloqueado quando o texto cita o comando `gh pr merge`. Nesse caso, escreva a descrição em um arquivo e use `gh pr create --body-file <arquivo>`.
