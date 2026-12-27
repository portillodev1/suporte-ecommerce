#!/usr/bin/env bash
# Cria o worktree de uma tarefa e inicia o agente nele. A branch parte do commit atual.
# Uso: scripts/run-agent.sh [--dry-run] <T1 a T10>
set -euo pipefail

usage() {
  echo "Uso: scripts/run-agent.sh [--dry-run] <T1 a T10>" >&2
  exit 2
}

dry_run=false
if [ "${1:-}" = "--dry-run" ]; then
  dry_run=true
  shift
fi
[ $# -eq 1 ] || usage

id="$1"
case "$id" in
  T1) branch=agent/t1-esqueleto-python ;;
  T2) branch=agent/t2-automacao ;;
  T3) branch=agent/t3-base-conhecimento ;;
  T4) branch=agent/t4-indexacao ;;
  T5) branch=agent/t5-busca ;;
  T6) branch=agent/t6-chat ;;
  T7) branch=agent/t7-tela-suporte ;;
  T8) branch=agent/t8-avaliacao ;;
  T9) branch=agent/t9-conversa ;;
  T10) branch=agent/t10-readme ;;
  *)
    echo "Tarefa inválida: $id" >&2
    usage
    ;;
esac

# run <comando...>: mostra o comando e, fora da simulação, executa.
run() {
  printf '+'
  printf " '%s'" "$@"
  printf '\n'
  "$dry_run" || "$@"
}

cd "$(dirname "${BASH_SOURCE[0]}")/.."
# O worktree fica no checkout principal, mesmo quando o script roda de dentro de outro worktree.
main_root="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"
worktree="$main_root/.worktrees/$id"

prompt="Implemente só a tarefa $id. Leia AGENTS.md, .specs/STATE.md, a $id em \
.specs/features/suporte-rag/tasks.md, os requisitos que ela cita em spec.md e as partes \
relacionadas do design.md. Você já está no worktree da tarefa, na branch $branch: não saia dele. \
Cumpra os critérios de \"Done when\", rode scripts/check.sh all, faça commits pequenos e abra o PR. \
Não faça merge."

# Com a pasta ocupada, o git falharia só depois de criar a branch. A simulação apenas avisa.
if [ -e "$worktree" ]; then
  echo "A pasta já existe: $worktree" >&2
  "$dry_run" || exit 1
fi

# Se a branch já existir, o git recusa sem criar nada e o script para aqui.
run git worktree add -b "$branch" "$worktree"
run cd "$worktree"
# O MCP mcp-tools-py precisa do backend/.venv.
run uv sync --locked --directory backend
run claude -p "$prompt"
