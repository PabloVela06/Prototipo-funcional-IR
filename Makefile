# Makefile (raíz del repo). En Windows sin make: `uv run python scripts/tasks.py <tarea>` hace lo mismo.
.PHONY: setup doctor test check e2e run seed

setup:   ## Deja el entorno listo desde cero (idempotente)
	bash scripts/setup.sh

doctor:  ## Comprueba el entorno (rápido, pocos segundos)
	bash scripts/check-env.sh

test:    ## Tests unitarios y de integración (rápido)
	uv run pytest

check:   ## Todo lo que pasa la CI: lint, formato, tipos, tests y validadores de contrato, PROGRESS.md y trazabilidad
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy
	uv run pytest
	uv run python scripts/check_feature_list.py
	uv run python scripts/check_progress.py
	uv run python scripts/check_trazabilidad.py

e2e:     ## Tests end-to-end con Playwright (levanta la app con datos de seed y fecha fija)
	uv run pytest -m e2e -p no:cacheprovider

run:     ## Arranca la app en http://127.0.0.1:8000
	uv run uvicorn app.main:crear_app --factory --reload --port 8000

seed:    ## Reinicia la base de datos con los datos de demostración
	uv run python -m app.db.seed --reset
