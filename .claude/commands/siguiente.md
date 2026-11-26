---
description: Abre la siguiente funcionalidad: comprueba el estado, reúne el contexto justo y propone el plan de tests antes de programar
allowed-tools: Read, Grep, Glob, Bash(git status*), Bash(make check), Bash(uv run python scripts/tasks.py check)
---
Abre la siguiente funcionalidad de `feature_list.json` (pareja de `/handoff`). No escribas código de
`app/` ni tests en este comando.

1. **Precondiciones.** `git status` limpio y `make check` en verde (sin make:
   `uv run python scripts/tasks.py check`). Lee "Estado actual" de PROGRESS.md:
   - Si hay **Bloqueos**, para y explícalos.
   - Si hay una funcionalidad **En curso**, retómala en lugar de empezar otra (WIP = 1).
2. **Elige** la funcionalidad del "Siguiente paso" o, si no hay, la primera con `"passes": false`.
   Muestra su id, descripción y pasos.
3. **Contexto justo.** Lee solo lo que cita: sus CU/REGN/RQF en `docs/req/<código>.md` (índice en
   `docs/req/INDICE.md`; no el `docs/requisitos.md` entero), los ADR que le afecten y, si toca la
   interfaz, su pantalla en `docs/analisis.md` y su nodo de Figma en `docs/ui.md` (con la skill
   `figma-design-to-code`: `get_metadata` y después `get_design_context` solo del frame `Contenido`).
4. **Dudas.** Si un paso es ambiguo o choca con `docs/` o un ADR, pregunta (restricción 1). No supongas.
5. **Plan de tests.** Presenta una tabla: paso → nombre del test (con el id de la funcionalidad y el
   código de PROTEUS) → **qué comprobará** → archivo de test → archivos de `app/` que tocará. Si la toca
   la UI, añade el E2E. Si cumple los criterios de `docs/plans/README.md`, propone escribir un plan.
   La columna "qué comprobará" es obligatoria: una frase corta (entrada o acción → resultado esperado,
   p. ej. "GET / con fecha 25/11/2026 → la cabecera contiene 25/11/2026"). Sin ella, el usuario no puede
   validar el plan sin leer los nombres de los tests.
6. **Espera el OK** del usuario.
7. Con el OK, marca la funcionalidad como **En curso** en PROGRESS.md y empieza por los tests (rojo),
   luego el código (verde). Al terminar: subagente `verificador` y `/handoff`.
