#!/usr/bin/env bash
# Cria o worktree de uma tarefa e inicia o agente nele. A branch parte do commit atual.
# Uso: scripts/run-agent.sh [--dry-run] <tarefa, como T16>
set -euo pipefail

usage() {
  echo "Uso: scripts/run-agent.sh [--dry-run] <tarefa, como T16>" >&2
  exit 2
}

dry_run=false
if [ "${1:-}" = "--dry-run" ]; then
  dry_run=true
  shift
fi
[ $# -eq 1 ] || usage

id="$1"
cd "$(dirname "${BASH_SOURCE[0]}")/.."
# A branch e a pasta da feature saem do título da tarefa, em .specs/features/*/tasks.md.
task="$(node scripts/specs.mjs "$id")" || usage
branch="${task%% *}"
feature="${task#* }"

# run <comando...>: mostra o comando e, fora da simulação, executa.
run() {
  printf '+'
  printf " '%s'" "$@"
  printf '\n'
  "$dry_run" || "$@"
}

# O worktree fica no checkout principal, mesmo quando o script roda de dentro de outro worktree.
main_root="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"
worktree="$main_root/.worktrees/$id"

prompt="Implemente só a tarefa $id. Leia AGENTS.md, .specs/STATE.md, a $id em \
$feature/tasks.md, os requisitos que ela cita em spec.md e as partes \
relacionadas do design.md, se houver. Você já está no worktree da tarefa, na branch $branch: não saia dele. \
Cumpra os critérios de \"Done when\", rode scripts/check.sh all, faça commits pequenos e abra o PR. \
Não faça merge."

# Com a pasta ocupada, o git falharia só depois de criar a branch. A simulação apenas avisa.
if [ -e "$worktree" ]; then
  echo "A pasta já existe: $worktree" >&2
  "$dry_run" || exit 1
fi
# O resumo pode ser outro: o que vale é já existir uma branch da mesma tarefa.
existing="$(git branch --all --list "${branch%%-*}-*" "*/${branch%%-*}-*" --format='%(refname:short)')"
if [ -n "$existing" ]; then
  echo "A $id já tem branch: ${existing//$'\n'/, }" >&2
  "$dry_run" || exit 1
fi

# Se a branch já existir, o git recusa sem criar nada e o script para aqui.
run git worktree add -b "$branch" "$worktree"
run cd "$worktree"
# O MCP mcp-tools-py precisa do backend/.venv.
run uv sync --locked --directory backend
run claude -p "$prompt"
