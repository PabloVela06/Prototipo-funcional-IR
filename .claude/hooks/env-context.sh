#!/usr/bin/env bash
# .claude/hooks/env-context.sh  (SessionStart)
# Capa de entorno: inyecta el estado del entorno al inicio de la sesión.
cd "$CLAUDE_PROJECT_DIR" || exit 0
echo "## Entorno"
if [ -f scripts/check-env.sh ]; then
  bash scripts/check-env.sh
else
  echo "AVISO: no se encuentra scripts/check-env.sh"
fi
echo
exit 0   # siempre 0: si no, la salida no llega al agente
