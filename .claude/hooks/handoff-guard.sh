#!/usr/bin/env bash
# .claude/hooks/handoff-guard.sh  (SessionEnd)
# Capa de estado: comprueba el cierre al salir y deja aviso para la siguiente sesión.
# El agente ya no ve nada de esto: solo escribe el archivo que lee SessionStart.
cd "$CLAUDE_PROJECT_DIR" || exit 0
[ -f scripts/check-handoff.sh ] || exit 0
reason=$(python -c 'import json,sys
try: print(json.load(sys.stdin).get("reason","other"))
except Exception: print("other")' 2>/dev/null)
mkdir -p .claude/state
if ! out=$(bash scripts/check-handoff.sh --quick 2>&1); then
  {
    echo "Sesión terminada el $(date '+%Y-%m-%d %H:%M') (motivo: $reason)"
    echo "$out"
  } > .claude/state/handoff-warning
fi
exit 0
