# MADEJA IR · Control de caducidades (MVP)

Prototipo funcional del sistema especificado por el equipo IR_G2-12 para la **Clínica del pie
Velázquez** (podólogo autónomo, único usuario): control de caducidades por envase, existencias por
grupo funcional, alertas por correo y compra sugerida. Asignatura de Ingeniería de Requisitos,
metodología MADEJA.

## Stack (versiones fijadas en `.python-version` y `uv.lock`)
Python 3.12 · FastAPI · Jinja2 + HTMX · SQLite + SQLAlchemy 2 · APScheduler 3 · uv · ruff · mypy
(estricto) · pytest · Playwright (Python). Sin Node, sin Docker (ver `docs/decisiones/ADR-001-stack.md`).

## Comandos
Sin `make` en Windows: `uv run python scripts/tasks.py <tarea>` (mismas tareas).

| Comando | Para qué |
|---|---|
| `make setup` | Entorno desde cero (idempotente) |
| `make doctor` | Comprobar el entorno (también se ejecuta al iniciar la sesión) |
| `make test` | Tests unitarios y de integración, mientras desarrollas |
| `make check` | **Lo que exige la CI**: ruff, formato, mypy, pytest (con los tests de arquitectura) y los validadores de contrato, `PROGRESS.md` y trazabilidad |
| `make e2e` | Tests de navegador (Playwright) |
| `make run` | App en http://127.0.0.1:8000 (al arrancar recarga los datos de demostración: `DATOS_DEMO_AL_ARRANCAR`, ADR-002) |
| `make seed` | Reinicia la base de datos con los datos de demostración |
| `uv run python scripts/exportar_proteus.py` | Regenera `docs/requisitos.md` y `docs/analisis.md` desde PROTEUS |
| `/autonomo N` (comando de Claude) | **Modo autónomo**: implementa las N siguientes funcionalidades sin intervención (ver su sección) |

## Dónde está cada cosa (lee solo lo que necesite la tarea)
- `docs/requisitos.md`: casos de uso, reglas (REGN), RQF, RNF y glosario. **Es la especificación.**
  No lo leas entero (~17.000 tokens): `docs/req/INDICE.md` y `docs/req/<código>.md` tienen un archivo
  por código (derivados: `scripts/dividir_requisitos.py`, un test comprueba que están al día).
- `docs/historial.md`: sesiones antiguas (PROGRESS.md solo guarda la última; no se carga al iniciar).
- `docs/analisis.md`: modelo de clases, diagramas de estado y descripción de cada pantalla.
- `docs/arquitectura.md`: capas, carpetas, modelo de datos y compra sugerida.
- `docs/ui.md`: pantalla → nodo de Figma → ruta → casos de uso, y los tokens.
- `docs/decisiones/ADR-*.md`: decisiones tomadas. **No las deshagas sin hablarlo.**
- `docs/plans/`: planes de trabajo de varias sesiones.
- Fuentes vivas: PROTEUS (MCP `proteus`, solo con PROTEUS abierto) y Figma (`CURjaZNsgftZGGht0cVk8X`).
  Si el repo y PROTEUS discrepan, **avisa**: no elijas por tu cuenta.

## Restricciones duras
1. **No inventes requisitos.** Si algo falta o es ambiguo en `docs/`, pregunta en el chat (salvo en
   el modo autónomo: ver su sección).
2. Cita el código de PROTEUS (CU-0xx, REGN-0xx, RQF-0xx) en el nombre o docstring de cada test y en
   cada commit. Usa siempre los códigos actuales de PROTEUS (pueden renumerarse: regenera `docs/`).
3. Las reglas de negocio van en `app/domain/`, nunca en routers ni plantillas (en parte, lo comprueba
   `tests/unit/test_arquitectura.py`).
4. Nunca uses `date.today()` ni `datetime.now()` fuera de `app/clock.py`: usa el `Reloj` (ADR-003)
   (lo comprueba `tests/unit/test_arquitectura.py`).
5. El sistema nunca registra ni envía un pedido por su cuenta (REGN-008, REST-002).
6. Colores y tipografía solo desde `static/css/tokens.css` (ver `docs/ui.md`) (lo comprueba
   `tests/unit/test_arquitectura.py`).
7. Dependencias: `uv sync --frozen` para instalar. Añadir una (`uv add`) requiere permiso.
8. Fuera del MVP (ADR-004): QR, el agente de IA que lee webs de proveedores, exportación PDF,
   CU-016 y CU-017. No los implementes. Los datos de proveedores salen del catálogo de prueba
   (ADR-006): nunca se piden a mano.
9. No escribas en PROTEUS ni en Figma salvo que te lo pidan expresamente.
10. No hagas `git push` ni `git commit --no-verify`: los hace el humano. Única excepción: `/autonomo N push`
    (ver «Modo autónomo»), donde el usuario autoriza subir la rama `autonomo/...`. El hook `pre-commit`
    (`.githooks/`) valida cada commit; `--no-verify` es solo para cambios de contrato aprobados.
11. Una funcionalidad a la vez (WIP = 1). No empieces otra sin cerrar la anterior.
12. Si `docs/requisitos.md` y un ADR discrepan, avisa: PROTEUS se alineó con ADR-005/006 el 26/11/2026.

## Definition of Done de una funcionalidad
1. Cada `step` de la funcionalidad tiene un test que lo cubre y nombra su id (p. ej. `env-01`).
2. `make check` pasa.
3. Si toca la UI: un E2E en `tests/e2e/` y una captura comparada con el nodo de Figma.
4. El subagente `verificador` lo confirma. Solo entonces `passes: true`.

## Continuidad entre sesiones
- Al empezar recibes el estado de PROGRESS.md. Trabaja en UNA funcionalidad de `feature_list.json`:
  la indicada en "Siguiente paso", o la primera con `passes: false`.
- Antes de escribir código de una funcionalidad, sigue `.claude/commands/siguiente.md` (`/siguiente`):
  contexto justo, dudas, plan de tests paso → test y OK del usuario.
- `feature_list.json`: solo puedes cambiar `passes` a true, y solo cuando todos sus `steps` estén
  cubiertos por tests que pasan. No añadas, borres ni reescribas funcionalidades; si crees que falta o
  sobra alguna, dilo en el chat. `scripts/check_feature_list.py` lo comprueba en `make check`.
- Si propones un cambio del contrato, escríbelo en `docs/propuestas/contrato-AAAA-MM-DD.md` con cada
  paso **antes → después** (❌ / ✅) y el motivo. Lo aprueba y aplica un humano.
- Cuando una funcionalidad pase a `passes: true`, o antes de terminar la sesión, sigue los pasos de
  `.claude/commands/handoff.md` (`/handoff`). No empieces otra funcionalidad sin haber cerrado la
  anterior.
- Nunca borres entradas de "Decisiones vigentes" ni de "Descartado" en PROGRESS.md.
- Antes de probar un enfoque, comprueba que no está en "Descartado".
- El commit de una funcionalidad incluye los cambios en PROGRESS.md y feature_list.json.

## Modo autónomo (solo si lo lanza el usuario)
`/autonomo N` implementa las N siguientes funcionalidades sin intervención, como `/siguiente` y
`/handoff` pero de principio a fin. Un orquestador (`.claude/commands/autonomo.md`) lanza por cada
funcionalidad un subagente `implementador` (`.claude/agents/implementador.md`, contexto limpio), después
el `verificador`, y él mismo comprueba y hace el commit. **Estás en modo autónomo solo si ejecutas
`/autonomo` o tu mensaje empieza por `MODO AUTÓNOMO ·`**; en cualquier otro caso, pregunta como siempre.

En ese modo, y solo ahí, el usuario ha delegado las decisiones: lo que propones se da por aprobado.
No preguntes ni esperes OK (restricción 1; pasos 4-6 de `/siguiente`). Decide con las reglas de
`implementador.md` (la opción más pequeña y conservadora; requisitos y ADR por encima del Figma) y deja
cada decisión por escrito en `docs/plans/auto/` y en PROGRESS.md.

No cambia nada más: Definition of Done, subagente `verificador` (lo lanza el orquestador; `passes` solo
con su visto bueno), contrato, sin dependencias nuevas, sin `--no-verify` y sin `git push` salvo lo de abajo. El
`implementador` no hace `git add` ni `git commit`: deja el mensaje en `var/autonomo/commit-msg.txt` y
el orquestador confirma tras comprobar `check`, el contrato y `check-handoff.sh`. Ante un bloqueo real,
escríbelo en «Bloqueos» y termina: el orquestador se detiene.

**Subir los commits.** `/autonomo N push` es la autorización expresa del usuario para que el orquestador
ejecute, una vez y al final, `git push -u origin <rama>` con la rama `autonomo/...` y nada más: nunca
`--force`, nunca `main`, nunca otra rama. Si falla o una regla de permisos lo impide, no lo esquives:
informa. Sin el argumento `push`, el `git push` sigue siendo siempre del humano.
