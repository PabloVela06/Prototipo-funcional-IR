#!/usr/bin/env bash
# scripts/check-env.sh — Comprobación rápida del entorno (make doctor y hook SessionStart).
# Sale con 0 si todo lo imprescindible está bien; los AVISOS no hacen fallar.
cd "$(dirname "$0")/.." || exit 1
err=0
ok()    { echo "OK     $1"; }
aviso() { echo "AVISO  $1"; }
fallo() { echo "ERROR  $1"; err=1; }

# Runtime y gestor de paquetes
if command -v uv >/dev/null; then ok "uv $(uv --version | awk '{print $2}')"; else fallo "falta uv: winget install astral-sh.uv"; fi
want=$(cat .python-version 2>/dev/null)
have=$(uv run --no-sync python -c 'import sys;print("%d.%d"%sys.version_info[:2])' 2>/dev/null)
if [ -n "$have" ] && [ "$have" = "$want" ]; then ok "Python $have"; else fallo "Python ${have:-no instalado} (se espera $want): ejecuta make setup"; fi

# Dependencias sincronizadas con el lockfile
if uv sync --frozen --check >/dev/null 2>&1; then ok "dependencias sincronizadas con uv.lock"; else fallo "el entorno no coincide con uv.lock: ejecuta make setup"; fi

# Configuración y datos
if [ -f .env ]; then ok ".env presente"; else fallo "falta .env: copia .env.example a .env (o make setup)"; fi
if [ -f var/madeja.db ]; then ok "base de datos var/madeja.db"; else aviso "no existe var/madeja.db (se crea al arrancar o con make seed)"; fi

# Navegador de los E2E (Playwright/Chromium): si falta, make e2e falla al arrancar
if uv run --no-sync python -c 'import os,sys
from playwright.sync_api import sync_playwright
p=sync_playwright().start(); ok=os.path.exists(p.chromium.executable_path); p.stop(); sys.exit(0 if ok else 1)' >/dev/null 2>&1; then ok "navegador de Playwright (Chromium)"
else aviso "falta el navegador de los E2E: uv run playwright install chromium (o make setup)"; fi

# Herramientas
command -v make >/dev/null && ok "make" || aviso "no hay make: usa 'uv run python scripts/tasks.py <tarea>' o winget install ezwinports.make"

# Hook de git pre-commit
[ "$(git config core.hooksPath)" = ".githooks" ] && ok "hook pre-commit activo" || aviso "hook pre-commit inactivo: git config core.hooksPath .githooks (o make setup)"

# Deriva de la especificación: repo de PROTEUS desfasado o docs/ sin regenerar
repo=$(grep -E '^PROTEUS_REPO=' .env 2>/dev/null | cut -d= -f2-)
if [ -z "$repo" ]; then
  ini="$HOME/proteus/proteus-core/proteus.ini"
  proy=$(grep -E '^last_project_opened' "$ini" 2>/dev/null | cut -d= -f2- | sed 's/^ *//')
  [ -n "$proy" ] && repo=$(git -C "$proy" rev-parse --show-toplevel 2>/dev/null)
fi
if [ -n "$repo" ] && git -C "$repo" rev-parse >/dev/null 2>&1; then
  rama=$(git -C "$repo" branch --show-current)
  atras=$(git -C "$repo" rev-list --count HEAD..origin/main 2>/dev/null || echo 0)
  if [ "${atras:-0}" -gt 0 ]; then aviso "PROTEUS (rama $rama) va $atras commits por detrás de origin/main (último fetch): fusiona main antes de escribir en él"
  else ok "PROTEUS al día con origin/main (rama $rama, último fetch)"; fi
  [ -n "$(git -C "$repo" status --porcelain 2>/dev/null)" ] && aviso "el repo de PROTEUS tiene cambios sin commit"
  t_proteus=$(git -C "$repo" log -1 --format=%ct 2>/dev/null || echo 0)
  t_docs=$(git log -1 --format=%ct -- docs/requisitos.md 2>/dev/null || echo 0)
  [ "${t_proteus:-0}" -gt "${t_docs:-0}" ] && aviso "docs/ es anterior al último commit de PROTEUS: uv run python scripts/exportar_proteus.py"
else
  aviso "no encuentro el repo de PROTEUS: pon PROTEUS_REPO=<ruta> en .env para detectar deriva"
fi

# PROTEUS (fuente de la especificación; el MVP no depende de él)
if curl -s -m 2 -o /dev/null http://127.0.0.1:8731/mcp 2>/dev/null; then ok "PROTEUS MCP en 127.0.0.1:8731"
else aviso "PROTEUS no responde en 127.0.0.1:8731: ábrelo si vas a consultar la especificación"; fi

exit $err
