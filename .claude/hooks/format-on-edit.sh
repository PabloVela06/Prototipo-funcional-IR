#!/usr/bin/env bash
# .claude/hooks/format-on-edit.sh  (PostToolUse: Edit | Write | MultiEdit)
# Retroalimentación inmediata: formatea el .py que el agente acaba de editar y le devuelve los
# errores de lint que queden (exit 2 = el mensaje de stderr llega al agente).
cd "$CLAUDE_PROJECT_DIR" || exit 0
archivo=$(python -c 'import json,sys
try: print(json.load(sys.stdin).get("tool_input",{}).get("file_path",""))
except Exception: print("")' 2>/dev/null)
case "$archivo" in
  *.py) ;;
  *) exit 0 ;;
esac
[ -f "$archivo" ] || exit 0
uv run --no-sync ruff format -q "$archivo" >/dev/null 2>&1
if ! salida=$(uv run --no-sync ruff check --fix -q "$archivo" 2>&1); then
  echo "ruff encontró problemas en $archivo:" >&2
  echo "$salida" | head -20 >&2
  exit 2
fi
exit 0
