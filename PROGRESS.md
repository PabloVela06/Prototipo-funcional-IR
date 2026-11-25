# Progreso

## Estado actual
_Actualizado: 2026-11-26, sesión 1 (harness y revisión del contrato)_

- **En curso:** harness. Ninguna funcionalidad de `feature_list.json` iniciada.
- **Estado del repo:** esqueleto FastAPI (`/` y `/salud`) con reloj inyectable; `make check` en verde.
  Harness: Makefile + `scripts/tasks.py`, `setup.sh`, `check-env.sh`, permisos y hooks en
  `.claude/settings.json`, `/handoff`, subagente `verificador`, CI de GitHub, docs exportadas de PROTEUS.
- **Siguiente paso:** (2026-11-27) el usuario quiere seguir configurando `/handoff`
  (`.claude/commands/handoff.md`, `scripts/check-handoff.sh`) antes de programar. Después,
  `feature_list.json` ya está revisado y fijado (24 funcionalidades). Resolver con el equipo
  las preguntas abiertas de abajo (no bloquean `base-01`). Empezar por `base-01`: maquetar el menú lateral y la cabecera a partir de los nodos
  `1:682` (menú) y `2:4` (Inicio) de Figma (`docs/ui.md`), en `templates/base.html` y
  `templates/components/`.
- **Bloqueos y preguntas abiertas:**
  1. CU-009 en PROTEUS dice ahora que los precios se leen de la web de cada proveedor (RINT-004) y que
     REST-003 "habría que corregirla". El MVP usa el último precio pagado o el introducido a mano
     (ADR-004). ¿Lo confirma el equipo?
  2. ¿De dónde salen los gastos de envío de cada proveedor? Ningún requisito los define (comentarios de
     CU-009 y CU-012). Propuesta: campo editable en la compra sugerida.
  3. Si el equipo estuvo apagado y un envase pasa directamente de más de 30 días a menos de 15, ¿se
     envía un aviso por cada umbral superado o solo por el más próximo? (CU-005 paso 3, alert-04).
  4. Inconsistencias de ADR-005 pendientes de confirmar.

## Decisiones vigentes
- Stack Python monolítico, renderizado en servidor (ADR-001).
- SQLite sin migraciones mientras no haya datos reales (ADR-002).
- Reloj inyectable; prohibido `date.today()` fuera de `app/clock.py` (ADR-003).
- Alcance del MVP y lo que queda fuera (ADR-004).
- Resolución provisional de inconsistencias (ADR-005).

## Descartado
- Docker / devcontainer: un solo proceso con SQLite que debe ejecutarse en el PC Windows de la clínica
  (RINT-005, RQNF-005). No aporta nada.
- React / Tailwind: requieren Node y un segundo `make check` (ADR-001).
- `jq` en los hooks: no está instalado en Windows; se usa Python, que ya es obligatorio.

## Historial
### 2026-11-25 · sesión 1 · harness
- Hecho: repo git, uv (Python 3.12, `uv.lock`), esqueleto FastAPI con 2 tests, Makefile/tasks.py,
  setup idempotente (probado dos veces), doctor, permisos, CI, `CLAUDE.md`, docs exportadas de
  PROTEUS (`scripts/exportar_proteus.py`), ADR-001…005, borrador de `feature_list.json` (23
  funcionalidades).
- Revisión del contrato con el usuario: reordenado por dependencias reales (cat-03 tras ent-01; pasos
  que usaban pantallas o datos posteriores movidos a prov/inv/env → ped-01, ent-02, cad-01,
  inicio-01), añadido RQF-019 (productos por marca) y la pantalla 11 del grupo, compra-01 partida en
  compra-01/02 (la antigua compra-02 pasa a compra-03), alert-04 redactado literal de CU-005. Total: 24.
- Descubierto: en Windows no hay `make` ni `jq`. Los textos de PROTEUS usan una numeración antigua de
  reglas (RN-xx); hay una tabla de equivalencias en `docs/requisitos.md`.
