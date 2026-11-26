#!/usr/bin/env bash
# .claude/hooks/format-on-edit.sh  (PostToolUse: Edit | Write | MultiEdit)
# Retroalimentación inmediata: formatea el .py que el agente acaba de editar y le devuelve los
# errores de lint que queden (exit 2 = el mensaje de stderr llega al agente).
cd "$CLAUDE_PROJECT_DIR" || exit 0
# Solo archivos .py dentro del proyecto (no el scratchpad ni otros repos).
archivo=$(python -c 'import json,os,sys
try: f=json.load(sys.stdin).get("tool_input",{}).get("file_path","")
except Exception: f=""
norm=lambda p: os.path.normcase(os.path.realpath(p))
raiz=norm(os.environ.get("CLAUDE_PROJECT_DIR","."))
print(f if f and norm(f).startswith(raiz+os.sep) else "")' 2>/dev/null)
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
