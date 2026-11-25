#!/usr/bin/env bash
# scripts/check-handoff.sh
# Lista lo pendiente del cierre de sesión. Sale con 0 solo si el cierre está completo.
#   Sin argumentos: comprobación completa (la usa /handoff).
#   --quick: igual, pero sin make check (la usa el hook SessionEnd).
cd "${CLAUDE_PROJECT_DIR:-$(dirname "$0")/..}" || exit 1
quick=0; [ "${1:-}" = "--quick" ] && quick=1
base=$(cat .claude/state/session-start-sha 2>/dev/null)
p=()

# 1. Nada sin commit
[ -n "$(git status --porcelain)" ] && p+=("Hay cambios sin commit")

# 2 y 3. Solo si hubo commits en esta sesión
if [ -n "$(git rev-parse --verify -q HEAD)" ] && [ "$(git rev-parse HEAD)" != "$base" ]; then
  rango="${base:-$(git rev-list --max-parents=0 HEAD | tail -1)}"
  if [ -n "$base" ]; then
    git diff --quiet "$base" HEAD -- PROGRESS.md \
      && p+=("Hay commits nuevos pero PROGRESS.md no se actualizó")
  fi
  git diff "$rango" HEAD -- app tests \
    | grep -qE '^\+.*(breakpoint\(\)|pdb\.set_trace|console\.log|debugger)' \
    && p+=("Queda código de depuración en el diff de la sesión")
  git diff "$rango" HEAD -- app \
    | grep -qE '^\+[^#]*\bprint\(' \
    && p+=("Queda un print( en app/ (usa logging o quítalo)")
fi

# 4. Verificación completa (solo en modo normal)
if [ "$quick" -eq 0 ]; then
  if command -v make >/dev/null; then
    make check >/dev/null 2>&1 || p+=("make check falla")
  else
    uv run python scripts/tasks.py check >/dev/null 2>&1 || p+=("make check falla")
  fi
fi

# Resultado
if [ ${#p[@]} -eq 0 ]; then
  echo "Cierre completo"
  exit 0
fi
printf -- '- %s\n' "${p[@]}"
exit 1
