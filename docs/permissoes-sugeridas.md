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
      "Bash(node --test scripts/)",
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

Os dois MCPs do `.mcp.json` também pedem aprovação. Abra o `claude` na pasta do projeto e aprove quando ele perguntar.

## Cuidados

- Rodar testes executa código do repositório. Liberar `pytest`, `npm` ou `check.sh` equivale a deixar o agente executar o código que ele mesmo escreveu.
- `git push -u origin agent/*` também casa com `agent/x:main`. Quem impede esse push é a proteção da `main` no GitHub.
- Não libere `Bash(git *)`, `Bash(gh *)`, `Bash(uv run *)` nem `Bash(npx *)`: são amplos demais.
- Não use `--dangerously-skip-permissions`.

## Limite dos bloqueios

Os bloqueios comparam o texto do comando. Eles pegam `gh pr merge` e `git push` com `--force`, `--force-with-lease` ou `-f`, em qualquer posição e com `git -C`. Não pegam formas indiretas, como `gh api`, `sh -c '...'` ou `git push origin +branch`. A barreira de verdade é a proteção da `main`.
