#!/usr/bin/env bash
# Roda em paralelo lint, formatação, tipos, segurança, testes e build.
# Uso: scripts/check.sh [backend|frontend|all]
set -uo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
target="${1:-all}"
logs="$(mktemp -d)"
names=()
pids=()

cleanup() {
  # Em uma interrupção, encerra só as verificações que este script iniciou.
  [ ${#pids[@]} -eq 0 ] || kill "${pids[@]}" 2>/dev/null
  rm -rf "$logs"
}
trap cleanup EXIT
trap 'exit 130' INT TERM

# start <nome> <pasta> <comando...>
start() {
  local name="$1" dir="$2"
  shift 2
  (cd "$root/$dir" && exec "$@") >"$logs/$name" 2>&1 </dev/null &
  names+=("$name")
  pids+=("$!")
}

start_backend() {
  (cd "$root/backend" && uv sync --locked --quiet) || exit 1
  local run=(uv run --no-sync)
  start backend:lint backend "${run[@]}" ruff check .
  start backend:format backend "${run[@]}" ruff format --check .
  start backend:types backend "${run[@]}" mypy
  start backend:security backend "${run[@]}" bandit -q -r src
  start backend:audit backend "${run[@]}" pip-audit --skip-editable
  start backend:test backend "${run[@]}" pytest --cov
}

start_frontend() {
  # O npm ci só roda quando o package-lock.json mudou desde a última instalação.
  if [ ! "$root/frontend/node_modules/.package-lock.json" -nt "$root/frontend/package-lock.json" ]; then
    (cd "$root/frontend" && npm ci --no-audit --no-fund) || exit 1
  fi
  start frontend:lint frontend npm run lint
  start frontend:format frontend npx --no-install prettier --check .
  start frontend:test frontend npm test -- --no-watch
  start frontend:build frontend npm run build
  # As duas ficam aqui porque precisam do Node, que no CI só existe neste job.
  start harness:docs . node scripts/harness.mjs
  # O ls falha quando nenhum arquivo casa: o Node sairia com 0 sem rodar nada.
  start scripts:test . bash -c "ls scripts/*.test.mjs && exec node --test 'scripts/*.test.mjs'"
}

case "$target" in
  backend) start_backend ;;
  frontend) start_frontend ;;
  all) start_backend && start_frontend ;;
  *)
    echo "Uso: scripts/check.sh [backend|frontend|all]" >&2
    exit 2
    ;;
esac

failed=()
for i in "${!pids[@]}"; do
  if wait "${pids[$i]}"; then
    echo "ok     ${names[$i]}"
  else
    echo "FALHOU ${names[$i]}"
    failed+=("${names[$i]}")
  fi
done
pids=()

[ ${#failed[@]} -eq 0 ] && echo "Tudo certo em ${SECONDS}s." && exit 0
for name in "${failed[@]}"; do
  printf '\n===== %s =====\n' "$name"
  cat "$logs/$name"
done
printf '\nFalhou: %s\n' "${failed[*]}" >&2
exit 1
