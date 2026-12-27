#!/usr/bin/env bash
# Mostra onde o trabalho parou: Git, Handoff, tarefas abertas e PRs. Só lê, não muda nada.
# Uso: scripts/session-start.sh
set -uo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
# Sem isto, o git status pode regravar o índice.
export GIT_OPTIONAL_LOCKS=0

section() { printf '\n== %s ==\n' "$1"; }

section "Git"
echo "Branch: $(git branch --show-current)"
changes="$(git status --short)"
echo "Árvore: ${changes:-limpa}"
git log -5 --format='%h %s'

section "Worktrees"
git worktree list

section "Handoff (.specs/STATE.md). Se contradiz o Git, vale o Git"
sed -n '/^## Handoff$/,$p' .specs/STATE.md | sed '1d;/^$/d'

section "Tarefas abertas (TAREFAS.md)"
grep '^- \[ \]' TAREFAS.md || echo "Nenhuma."

section "PRs abertos"
if ! command -v gh >/dev/null; then
  echo "Sem o gh: não dá para consultar."
else
  prs="$(gh pr list --limit 20 2>/dev/null)" || prs="O gh não respondeu: sem rede ou sem login."
  echo "${prs:-Nenhum.}"
fi

section "Próximo passo"
echo "Abra o AGENTS.md e só o arquivo que a sua tarefa pede."
