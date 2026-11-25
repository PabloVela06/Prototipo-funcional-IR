# Progreso

## Estado actual
_Actualizado: 2026-11-26, cierre de la sesión 1 (harness y revisión del contrato)_

- **En curso:** configuración del harness, junto con el usuario. Ninguna funcionalidad de
  `feature_list.json` iniciada (0/24 con `passes: true`).
- **Estado del repo:** esqueleto FastAPI (`app/main.py`: `/` y `/salud`) con reloj inyectable
  (`app/clock.py`). `make check` en verde: ruff, formato, mypy, 2 tests de integración y contrato
  0/24. `make e2e` en verde (1 test). Harness completo y probado:
  - Instrucciones: `CLAUDE.md`, `docs/` (requisitos y análisis exportados de PROTEUS, arquitectura,
    ui, ADR-001…005).
  - Herramientas: `Makefile` + `scripts/tasks.py`, permisos en `.claude/settings.json`, subagente
    `.claude/agents/verificador.md`, CI en `.github/workflows/check.yml`.
  - Entorno: `scripts/setup.sh`, `scripts/check-env.sh`, `.env.example`, `.gitattributes`.
  - Estado: `feature_list.json` (24, revisado y fijado), `scripts/check_feature_list.py`, hooks en
    `.claude/hooks/`, `/handoff` y `scripts/check-handoff.sh`.
- **Siguiente paso:** seguir **configurando y revisando el harness en general con el usuario** antes
  de programar. No hay una tarea concreta prefijada: preguntar al usuario por qué parte quiere empezar
  (piezas en `CLAUDE.md`, `.claude/settings.json`, `.claude/hooks/`, `scripts/`). Conviene hacer en
  esa sesión la prueba de arranque en frío (¿se entiende el sistema, cómo se ejecuta, cómo se verifica
  y qué toca, leyendo solo el repo?). Cuando el usuario dé el harness por bueno, empezar `base-01`:
  menú lateral y cabecera desde los nodos de Figma `1:682` y `2:4` (`docs/ui.md`), en
  `templates/base.html` y `templates/components/`.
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
- El contrato (`feature_list.json`) solo lo cambia un humano: se valida con
  `check_feature_list.py --permitir-cambios` y va en un commit propio que explica el cambio (7b54ef6).
- Finales de línea LF en todo el repo (`.gitattributes`): bash falla con scripts CRLF.

## Descartado
- Docker / devcontainer: un solo proceso con SQLite que debe ejecutarse en el PC Windows de la clínica
  (RINT-005, RQNF-005). No aporta nada.
- React / Tailwind: requieren Node y un segundo `make check` (ADR-001).
- `jq` en los hooks: no está instalado en Windows; se usa Python, que ya es obligatorio.

## Historial
### 2026-11-26 · sesión 1 (cierre) · harness
- Hecho: probado el harness de punta a punta.
  - `setup.sh` dos veces sin errores.
  - `doctor` con salida 0.
  - Un test roto hace fallar `check`.
  - El guardián rechaza editar o borrar funcionalidades y acepta cambiar solo `passes`.
  - Salir con cambios sin commit deja un aviso que ve la siguiente sesión.
  - `check-handoff.sh` con el árbol limpio: "Cierre completo".
  - E2E con Chromium en verde.
- Hecho: contrato revisado con el usuario (9 correcciones, 23 → 24) y commit propio 7b54ef6.
- Descubierto: el usuario escribió "/handoff" para invocar el comando de cierre, no para configurarlo.
  La nota anterior de "Siguiente paso" (b86d016) lo interpretó mal; corregida aquí.
- Pendiente fuera del repo: el `git push` a GitHub (lo hace el usuario) y las 4 preguntas abiertas
  al equipo.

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
