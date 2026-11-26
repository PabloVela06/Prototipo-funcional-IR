#!/usr/bin/env bash
# .claude/hooks/progress-context.sh  (SessionStart: startup | clear | compact)
# Capa de estado: marca el inicio de la sesión e inyecta el estado del trabajo.
# Adaptado de los apuntes: se usa Python en lugar de jq (no disponible en Windows).
cd "$CLAUDE_PROJECT_DIR" || exit 0
input=$(cat)
source=$(printf '%s' "$input" | python -c 'import json,sys
try: print(json.load(sys.stdin).get("source","startup"))
except Exception: print("startup")' 2>/dev/null)
mkdir -p .claude/state

# 1. Commit de referencia de la sesión (no se reinicia al compactar: es la misma sesión)
if [ "$source" != "compact" ]; then
  git rev-parse --verify -q HEAD > .claude/state/session-start-sha || true
fi

# 2. Aviso si la sesión anterior terminó sin cierre completo (lo escribe SessionEnd)
if [ -f .claude/state/handoff-warning ]; then
  echo "## AVISO: la sesión anterior terminó sin cierre completo"
  cat .claude/state/handoff-warning
  echo "Revisa git status y PROGRESS.md antes de empezar la tarea."
  echo
  rm .claude/state/handoff-warning
fi

# 3. Estado del trabajo
if [ -f PROGRESS.md ]; then
  # Solo «Estado actual»: «Decisiones vigentes» y «Descartado» son largos y no se cargan aquí.
  awk '/^## Decisiones vigentes/{exit} /^## Estado actual/{p=1} p' PROGRESS.md
  echo "## Decisiones vigentes y Descartado: no se cargan al iniciar (ahorro de contexto)."
  echo "Consúltalos en PROGRESS.md con Grep o Read cuando los necesites y, antes de probar un"
  echo "enfoque, comprueba que no está en «Descartado». Historial antiguo: docs/historial.md."
  echo
  echo "## Última sesión"
  awk '/^## Historial/{h=1; next} h && /^### /{n++} h && n==1' PROGRESS.md
  echo
else
  echo "AVISO: no existe PROGRESS.md. Créalo con la plantilla antes de empezar."
  echo
fi

# 4. Planes activos (solo las rutas; el agente los lee si los necesita)
active=$(grep -l '^- \*\*Estado:\*\* en ejecución' docs/plans/*.md 2>/dev/null)
if [ -n "$active" ]; then
  echo "## Planes en ejecución (léelos antes de trabajar en ellos)"
  echo "$active"
  echo
fi

# 5. Contrato y commits recientes
python scripts/check_feature_list.py 2>/dev/null | head -1
echo "## Commits recientes"
git log --oneline -10 2>/dev/null || echo "(sin commits todavía)"
exit 0
