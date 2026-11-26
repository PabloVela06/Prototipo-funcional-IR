#!/usr/bin/env bash
# scripts/setup.sh — Deja el entorno listo desde cero. Idempotente: ejecutarlo dos veces no rompe nada.
set -euo pipefail
cd "$(dirname "$0")/.."

command -v uv >/dev/null || { echo "ERROR: falta uv. Instálalo: https://docs.astral.sh/uv/ (winget install astral-sh.uv)"; exit 1; }

echo "1/5 Dependencias (modo congelado: no modifica uv.lock)"
uv sync --frozen

echo "2/5 Navegador para los E2E (Playwright/Chromium)"
uv run playwright install chromium >/dev/null

echo "3/5 Configuración local"
if [ ! -f .env ]; then
  cp .env.example .env
  echo "    .env creado desde .env.example"
else
  echo "    .env ya existe (no se toca)"
fi
mkdir -p var/outbox

echo "4/5 Base de datos"
if uv run python -c "import app.db.seed" 2>/dev/null; then
  if [ -f var/madeja.db ]; then
    echo "    var/madeja.db ya existe (para reiniciarla: make seed)"
  else
    uv run python -m app.db.seed --reset
  fi
else
  echo "    (aún no hay datos de seed: se crearán con la funcionalidad correspondiente)"
fi

echo "5/5 Hook de git pre-commit"
git config core.hooksPath .githooks && echo "    activado (.githooks/pre-commit)"

echo "Entorno listo. Siguiente: make doctor && make run"
