# El harness de MADEJA IR, explicado

Este documento describe, en lenguaje llano, cada pieza del *harness* de este prototipo: qué hace, dónde
está y cómo funciona, y en qué momento del trabajo se pone en marcha. Al final, un caso de uso recorre
una sesión normal de principio a fin para ver cómo se encadenan todas.

Un **harness** es todo lo que rodea al modelo de IA sin ser el modelo: las instrucciones que lee, las
herramientas que puede usar, el entorno donde trabaja, la memoria que conserva entre sesiones y las
comprobaciones que le dicen si lo ha hecho bien. El modelo escribe el código; el harness hace que ese
trabajo sea **fiable** (se comprueba por máquina) y **continuo** (una sesión nueva sabe dónde lo dejó la
anterior).

Para replicar este harness en otro proyecto está `informes/guia-crear-harness.md`. Este documento es el
complemento: no dice cómo construirlo, sino cómo funciona el que ya existe.

---

## Mapa rápido

| Subsistema | Pregunta que responde | Piezas principales |
|---|---|---|
| 1. Instrucciones | ¿Qué es el sistema y qué reglas sigo? | `CLAUDE.md`, `docs/`, ADR |
| 2. Herramientas | ¿Qué puedo hacer y qué tengo prohibido? | `Makefile`/`tasks.py`, permisos, MCP, comandos y subagentes |
| 3. Entorno | ¿Funciona mi máquina igual que la de los demás? | versiones fijadas, `setup`, `doctor`, `.env`, reloj inyectable |
| 4. Estado | ¿Qué está hecho, qué toca ahora y por qué? | `feature_list.json`, `PROGRESS.md`, hooks de sesión, `/siguiente`, `/handoff` |
| 5. Verificación | ¿Cómo sé que está bien? | tests, validadores, `make check`, pre-commit, hook de formato, verificador, CI |
| 6. Modo autónomo | ¿Puede trabajar solo varias funcionalidades seguidas? | `/autonomo`, `implementador`, `cerrador` |
| 7. Ahorro de contexto | ¿Cómo evito gastar tokens de más? | `docs/req/`, historial archivado, modelos por tarea |

Y cuándo se dispara cada cosa, de un vistazo:

| Momento | Qué se ejecuta solo | Qué lanza alguien |
|---|---|---|
| Abrir, limpiar o compactar la sesión | Hooks SessionStart: entorno + estado | — |
| Empezar una funcionalidad | — | `/siguiente` (persona) |
| Cada vez que el agente edita un archivo | Hook PostToolUse: formato y lint del `.py` | — |
| Mientras se programa | — | tests dirigidos (agente) |
| Antes de dar algo por terminado | — | subagente `verificador` |
| Cada `git commit` | Hook de git `pre-commit` | — |
| Cerrar la funcionalidad | — | `/handoff` (persona) |
| Salir de la sesión | Hook SessionEnd: comprueba el cierre | — |
| Cada `git push` a `main` o pull request | CI de GitHub (`make check`) | — |
| Trabajo sin supervisión | — | `/autonomo N` (persona) |

---

## 1. Instrucciones: qué es el sistema y qué reglas se siguen

El agente no recuerda nada entre sesiones. Todo lo que debe saber tiene que estar escrito en el repo y
ser fácil de encontrar. Este subsistema es «lo que el agente lee».

### `CLAUDE.md` (las instrucciones del proyecto)
- **Qué hace.** Es la primera página que lee el agente en cada sesión. Explica en dos líneas qué es el
  sistema, qué stack usa, qué comandos existen, dónde está cada documento, las 12 **restricciones
  duras** (por ejemplo: no inventar requisitos, la fecha solo a través del reloj, nada de `git push`),
  la **Definition of Done** y cómo continuar el trabajo entre sesiones.
- **Dónde y cómo.** En la raíz del repo. Claude Code lo carga automáticamente al iniciar. Es corto a
  propósito (~8 KB): enlaza a los documentos en lugar de copiarlos, y junto a cada restricción que se
  puede comprobar por máquina indica qué test la comprueba.
- **Cuándo se dispara.** Siempre, al inicio de cada sesión y de cada subagente.

### La especificación (`docs/requisitos.md`, `docs/analisis.md`, `docs/req/`)
- **Qué hace.** Es la fuente de verdad de lo que hay que construir: casos de uso (CU), reglas de
  negocio (REGN), requisitos funcionales y no funcionales (RQF, RQNF), restricciones y glosario, más el
  modelo de clases y la descripción de cada pantalla.
- **Dónde y cómo.** Los requisitos viven en PROTEUS, la herramienta del equipo. El script
  `scripts/exportar_proteus.py` los lee por su servidor MCP y genera `docs/requisitos.md` y
  `docs/analisis.md`; no se editan a mano. Como `requisitos.md` pesa unos 17.000 tokens,
  `scripts/dividir_requisitos.py` lo parte en un archivo por código (`docs/req/CU-011.md`,
  `docs/req/REGN-014.md`…, 99 archivos) con un índice (`docs/req/INDICE.md`).
- **Cuándo se dispara.** El exportador, a mano, cuando cambia PROTEUS (`make doctor` avisa si `docs/` se
  ha quedado atrás). Los agentes leen solo los archivos de `docs/req/` que cita su funcionalidad, al
  abrirla.

#### `requisitos.md` frente a `analisis.md`: el *qué* y el *cómo se organiza*
Los dos salen de PROTEUS con el mismo script, pero de **dos documentos distintos** de la metodología
MADEJA, y responden a preguntas diferentes:

| | `docs/requisitos.md` | `docs/analisis.md` |
|---|---|---|
| Documento de origen en PROTEUS | La **ERS** (Especificación de Requisitos del Sistema) | El **Documento de Análisis** |
| Pregunta que responde | ¿**Qué** debe hacer el sistema y con qué reglas? | ¿**Cómo se organiza** el sistema para hacerlo? |
| Punto de vista | El del cliente y el negocio: comportamiento observable | El del analista: estructura interna y pantallas |
| Contenido | Alcance, objetivos de negocio (OBJN), actores, casos de uso (CU) con sus pasos, requisitos generales (RQG), reglas de negocio (REGN), requisitos funcionales (RQF) y no funcionales (RQNF), restricciones técnicas (REST), requisitos de integración (RINT) y glosario | Arquitectura lógica, **modelo de clases** (cada clase con sus atributos), **diagramas de estado** (p. ej. los estados de un pedido), secuencias, **descripción de cada pantalla** y de su navegación, servicios consumidos y trazabilidad |
| Elementos con código | Sí: cada CU, REGN, RQF… tiene su código, y los tests y commits lo citan | No: describe clases y pantallas, no requisitos numerados |
| Tamaño | ~67 KB (~17.000 tokens), partido en `docs/req/` | ~31 KB, sin partir: se busca la sección con Grep |
| Quién lo usa y cuándo | `/siguiente`, el implementador y el verificador, para saber qué debe cumplir cada paso | `/siguiente` y el implementador, solo si la funcionalidad toca la interfaz o el modelo de datos, para ver los campos y el comportamiento de la pantalla |
| Peso en caso de conflicto | **Manda.** Junto con los ADR, prevalece sobre el análisis y sobre Figma | Cede: si contradice un requisito o un ADR, se sigue el requisito y se deja la pregunta para el equipo |
| Validación por máquina | `check_trazabilidad.py` comprueba que los códigos citados existen aquí, y un test, que `docs/req/` está al día | Ninguna (no tiene códigos que validar) |

Un ejemplo con una misma funcionalidad, la recepción de un pedido:
- `requisitos.md` dice **qué** pasa: el caso de uso CU-001 enumera los pasos (el usuario elige el pedido
  e indica cuántos envases han llegado), y las reglas fijan las condiciones: REGN-015 (un pedido puede
  llegar en varios envíos y cerrarse como incompleto) y REGN-016 (el producto de cada lote debe
  coincidir con el de su línea).
- `analisis.md` dice **cómo se organiza**: qué atributos tienen las clases del modelo (pedido, línea,
  lote, envase), por qué estados pasa un pedido según su diagrama de estado (Pendiente → Recibido, o
  Cerrado incompleto) y qué campos y botones tiene la pantalla de entradas.

El diseño visual final no está en ninguno de los dos: está en **Figma**, y `docs/ui.md` dice qué nodo
corresponde a cada pantalla. El análisis describe la pantalla con palabras; Figma la dibuja.

### Arquitectura, interfaz y decisiones (`docs/arquitectura.md`, `docs/ui.md`, `docs/decisiones/`)
- **Qué hace.** `arquitectura.md` dice dónde va cada cosa (capas, carpetas, modelo de datos).
  `ui.md` relaciona cada pantalla con su nodo de Figma, su ruta y sus casos de uso, y define los tokens
  de diseño. Los **ADR** (7) registran cada decisión importante con sus alternativas: el stack, la
  persistencia sin migraciones, el reloj, el alcance del MVP, cómo se resolvieron las incoherencias de
  la especificación, el catálogo de proveedores de prueba y la recepción en varios envíos.
- **Dónde y cómo.** Markdown en `docs/`. Los ADR no se deshacen sin hablarlo (lo dice `CLAUDE.md`).
- **Cuándo se dispara.** Se consultan al abrir una funcionalidad que los toca.

### Planes y propuestas (`docs/plans/`, `docs/propuestas/`)
- **Qué hace.** Un **plan** es el diseño acordado de un trabajo largo; mientras está activo lleva la
  línea `- **Estado:** en ejecución` y el hook de inicio lo anuncia. En `docs/plans/auto/` están los
  planes del modo autónomo, uno por funcionalidad, con las decisiones tomadas sin confirmar. Una
  **propuesta** es un cambio del contrato de funcionalidades escrito en formato antes → después para que
  lo apruebe una persona.
- **Cuándo se dispara.** El plan, al abrir un trabajo grande. La propuesta, cuando el agente cree que el
  contrato está mal.

---

## 2. Herramientas: qué puede hacer el agente y qué no

### Comandos del proyecto (`Makefile` y `scripts/tasks.py`)
- **Qué hace.** Empaqueta las tareas en nombres fijos: `setup` (prepara el entorno), `doctor`
  (diagnóstico), `test`, `check` (todo lo que exige la CI), `e2e` (navegador), `run` y `seed` (datos de
  demostración). Así el agente no improvisa comandos y todos verifican igual.
- **Dónde y cómo.** El `Makefile` en la raíz. Como Windows no trae `make`, `scripts/tasks.py` hace lo
  mismo (`uv run python scripts/tasks.py check`) y busca el `bash` de Git for Windows. Las dos listas se
  mantienen idénticas a mano.
- **Cuándo se dispara.** Cuando alguien (persona o agente) quiere ejecutar, probar o verificar.

### Permisos (`.claude/settings.json`)
- **Qué hace.** Decide qué puede hacer el agente sin preguntar, qué necesita confirmación y qué tiene
  prohibido siempre.
  - **Permitido**: los comandos del proyecto, leer git, `git add` y `git commit`, consultar PROTEUS y
    subir solo una rama `autonomo/*`.
  - **Con confirmación**: añadir o quitar dependencias y escribir en PROTEUS.
  - **Prohibido**: `git reset --hard`, `rm -rf`, leer `.env`, borrar en PROTEUS, `git commit
    --no-verify` o `-n`, y el modo del validador del contrato que permite cambiarlo.
- **Dónde y cómo.** Claude Code consulta este archivo antes de cada herramienta. Lo prohibido gana a lo
  permitido. El commit está permitido porque la barrera real es el hook `pre-commit` (sección 5), que no
  se puede saltar.
- **Cuándo se dispara.** Antes de cada llamada a una herramienta.

### Servidores MCP (`.mcp.json`)
- **Qué hace.** Conecta al agente con PROTEUS (requisitos) por HTTP en `127.0.0.1:8731`. Figma se usa a
  través del conector personal del usuario.
- **Cuándo se dispara.** Cuando hay que consultar la especificación viva o el diseño. Solo funciona con
  PROTEUS abierto; el producto no depende de él.

### Comandos propios de Claude (`.claude/commands/`)
- **Qué hace.** Guiones que la persona lanza con `/nombre`: `/siguiente` abre una funcionalidad,
  `/handoff` la cierra y `/autonomo N` implementa varias sin supervisión. Se explican en las secciones 4
  y 6.
- **Dónde y cómo.** Archivos Markdown con una cabecera que limita las herramientas que puede usar cada
  uno (`allowed-tools`). Por ejemplo, `/siguiente` no puede editar archivos, solo leer y ejecutar
  `check`.

### El subagente verificador (`.claude/agents/verificador.md`)
- **Qué hace.** Un revisor independiente y escéptico. Recibe el id de una funcionalidad y dictamina
  APROBADO o RECHAZADO: comprueba que cada paso del contrato tiene un test que lo ejercita de verdad,
  que hay E2E si toca la interfaz, ejecuta `check` (y `e2e`) y revisa que no se han roto las
  restricciones de arquitectura.
- **Dónde y cómo.** Se ejecuta en un contexto limpio, con un modelo de nivel medio (`model: sonnet`) y
  **sin herramientas de edición**: no puede arreglar lo que encuentra, solo informar con un formato fijo
  (paso por paso, OK / FALTA / DÉBIL).
- **Cuándo se dispara.** Siempre antes de marcar una funcionalidad como terminada (`passes: true`). Lo
  lanza el agente principal o el orquestador del modo autónomo.

---

## 3. Entorno: que todos trabajen sobre lo mismo

### Versiones fijadas (`.python-version`, `uv.lock`, `pyproject.toml`)
- **Qué hace.** Fija la versión de Python (3.12) y la de cada dependencia, para que el código funcione
  igual en cualquier máquina y en la CI.
- **Dónde y cómo.** Se instala siempre en modo congelado (`uv sync --frozen`): si el entorno no coincide
  con el lockfile, falla en vez de actualizar. Añadir dependencias requiere permiso.
- **Cuándo se dispara.** En `setup`, en la CI y cuando `doctor` comprueba la sincronización.

### Puesta en marcha (`scripts/setup.sh`, `make setup`)
- **Qué hace.** Deja el entorno listo desde cero en cinco pasos: dependencias, navegador de los E2E,
  `.env` a partir de `.env.example` (sin pisar el existente), base de datos con datos de demostración y
  activación del hook de git.
- **Cómo.** Es idempotente: ejecutarlo dos veces no rompe nada.
- **Cuándo se dispara.** Al clonar el repo, o cuando `doctor` lo recomienda.

### Diagnóstico (`scripts/check-env.sh`, `make doctor`)
- **Qué hace.** Revisa en segundos el entorno y lo clasifica en OK / AVISO / ERROR, con el arreglo de
  cada fallo: `uv` y Python, dependencias sincronizadas, `.env`, base de datos, navegador de Playwright,
  `make`, hook de git activo y **deriva de PROTEUS** (la rama del equipo por detrás de `main`, cambios
  sin guardar, `docs/` más antiguo que el último commit de PROTEUS, servidor MCP sin responder).
- **Cómo.** Solo falla (ERROR) por lo que impide trabajar; lo externo es AVISO.
- **Cuándo se dispara.** **Al iniciar cada sesión** (lo ejecuta un hook) y cuando alguien escribe
  `make doctor`.

### Configuración local (`.env`, `.env.example`, `.gitignore`, `.gitattributes`)
- **Qué hace.** `.env` guarda la configuración de cada máquina: base de datos, correo, hora de la
  revisión diaria, ruta al repo de PROTEUS y `FECHA_FIJA` (para fijar «hoy» en demos). `.env.example`
  es la plantilla versionada. `.gitignore` deja fuera el entorno, los datos (`var/`) y el estado del
  harness (`.claude/state/`). `.gitattributes` fuerza finales de línea LF, porque los scripts de bash
  fallan con los de Windows.
- **Cuándo se dispara.** Al arrancar la app y los scripts.

### El reloj inyectable (`app/clock.py`, ADR-003)
- **Qué hace.** Toda la lógica que depende de «hoy» (caducidades, alertas a 30/15/3 días) pide la fecha
  a un objeto `Reloj` en lugar de a `date.today()`. En producción es el reloj del sistema; en los tests,
  un `RelojFijo`. Sin esto, un test que pasa hoy fallaría mañana.
- **Cómo.** Un test de arquitectura prohíbe usar la fecha del sistema fuera de este archivo.
- **Cuándo se dispara.** En cada operación que usa la fecha, y en cada test.

---

## 4. Estado: la memoria entre sesiones

Una sesión nueva no recuerda nada. Este subsistema guarda **qué hay que hacer**, **qué se ha hecho y
por qué**, y se lo entrega a la siguiente sesión.

### El contrato (`feature_list.json`)
- **Qué hace.** Lista las 24 funcionalidades del MVP, cada una con `id` (`env-01`), descripción,
  `steps` (comportamientos observables, cada uno convertible en un test) y `passes` (true o false). Es
  la lista de lo que hay que hacer y la medida del avance.
- **Dónde y cómo.** El agente **solo puede cambiar `passes` a true**, y solo con el visto bueno del
  verificador. Añadir, borrar o reescribir funcionalidades es cosa de una persona, mediante una
  propuesta en `docs/propuestas/`.
- **Cuándo se dispara.** Se lee al abrir una funcionalidad; se modifica al cerrarla.

### El guardián del contrato (`scripts/check_feature_list.py`)
- **Qué hace.** Comprueba el esquema del contrato y lo compara con el último commit: falla si se ha
  añadido, borrado, reordenado o reescrito una funcionalidad. Solo deja pasar el cambio de `passes`.
- **Cómo.** Tiene un modo `--permitir-cambios` para los cambios aprobados por una persona, prohibido al
  agente en los permisos.
- **Cuándo se dispara.** En `make check`, en el pre-commit, en la CI y en el hook de inicio (que muestra
  su primera línea: «24/24 funcionalidades con passes=true»).

### El diario (`PROGRESS.md`, `docs/historial.md`)
- **Qué hace.** Es la memoria narrativa. Tiene cuatro secciones fijas:
  - **Estado actual**: qué hay en curso, estado del repo, siguiente paso con archivos concretos,
    bloqueos, pendiente de aplicar y preguntas para el equipo.
  - **Decisiones vigentes**: qué se decidió y por qué.
  - **Descartado**: qué se probó y no funcionó, para no repetirlo.
  - **Historial**: solo la última sesión. Las anteriores se mueven a `docs/historial.md`.
- **Dónde y cómo.** Un comentario de cabecera fija las reglas de escritura (hechos, no narrativa).
  `scripts/archivar_historial.py` mueve las entradas antiguas del Historial al archivo, y
  `scripts/check_progress.py` comprueba que las cuatro secciones existen y en orden, que «Estado actual»
  tiene sus campos, que el comentario está cerrado y que el Historial tiene una sola entrada. Esto
  importa porque los hooks recortan el archivo por sus títulos: si uno desaparece, las sesiones nuevas
  dejarían de recibir el estado sin que nada fallara.
- **Cuándo se dispara.** Se lee al iniciar cada sesión (lo inyecta un hook) y se reescribe al cerrar
  cada funcionalidad.

### Hooks de inicio de sesión (`.claude/hooks/env-context.sh`, `progress-context.sh`)
- **Qué hace.** Al abrir la sesión, el agente recibe, sin pedirlo:
  1. El diagnóstico del entorno (`doctor`).
  2. Si la sesión anterior terminó mal, un **aviso**.
  3. «Estado actual» y la última sesión de `PROGRESS.md`. «Decisiones vigentes» y «Descartado» no se
     inyectan, para ahorrar contexto: se consultan con Grep cuando hacen falta.
  4. Los planes en ejecución.
  5. El estado del contrato y los 10 últimos commits.

  Además guarda el commit de inicio en `.claude/state/session-start-sha`, que después usa el
  comprobador de cierre para saber qué se hizo en esta sesión.
- **Dónde y cómo.** Registrados en `settings.json` para los eventos `startup`, `clear` y `compact`.
  Siempre salen con código 0, porque si no su salida no llega al agente.
- **Cuándo se dispara.** Al abrir una sesión, al hacer `/clear` y al compactar la conversación (al
  compactar no se reinicia el commit de inicio: es la misma sesión).

### Abrir una funcionalidad (`/siguiente`)
- **Qué hace.** Es el ritual de inicio de trabajo:
  1. Comprueba que el repo está limpio y `check` en verde.
  2. Si hay bloqueos, se para. Si hay algo «En curso», lo retoma (una funcionalidad a la vez).
  3. Elige la funcionalidad y lee **solo** el contexto que cita: sus requisitos en `docs/req/`, los ADR,
     su pantalla y su nodo de Figma (solo el área de contenido).
  4. Pregunta las dudas.
  5. Propone una tabla paso → test → qué comprobará → archivos.
  6. **Espera el OK** de la persona antes de programar.
- **Por qué es un comando y no un hook.** Un hook solo inyecta texto: no puede preguntar ni esperar.
- **Cuándo se dispara.** Lo lanza la persona al empezar a trabajar.

### Cerrar una funcionalidad (`/handoff` y `scripts/check-handoff.sh`)
- **Qué hace.** Es el ritual de cierre:
  1. `make check`.
  2. Marca `passes` solo en lo verificado.
  3. Reescribe «Estado actual», añade decisiones y descartes, añade la entrada de Historial y archiva
     las antiguas.
  4. Hace un commit conjunto de código, `PROGRESS.md` y `feature_list.json`, citando los códigos de
     PROTEUS.
  5. Ejecuta `check-handoff.sh` hasta que diga **«Cierre completo»**.

  `check-handoff.sh` comprueba que no queda nada sin commit, que `PROGRESS.md` se actualizó si hubo
  commits en la sesión, que no queda código de depuración ni `print(` en `app/`, y que `check` pasa.
- **Cuándo se dispara.** `/handoff` lo lanza la persona al terminar. `check-handoff.sh` lo ejecuta
  `/handoff` y, en su modo rápido, el hook de fin de sesión.

### Hook de fin de sesión (`.claude/hooks/handoff-guard.sh`)
- **Qué hace.** Al salir, ejecuta `check-handoff.sh --quick`. Si el cierre no está completo (cambios sin
  commit, `PROGRESS.md` sin actualizar…), escribe un aviso en `.claude/state/handoff-warning`.
- **Por qué así.** Al salir el agente ya no puede leer nada, así que el aviso se guarda para que lo
  muestre el hook de inicio de la **siguiente** sesión.
- **Cuándo se dispara.** Al cerrar la sesión de Claude Code.

---

## 5. Verificación: comprobar por máquina, no por confianza

La regla de fondo: **toda regla que puede comprobarse con código se comprueba con código**. Una regla
solo escrita depende de que el agente se acuerde.

### La pirámide de tests (`tests/`)
- **Qué hace.**
  - **Unitarios** (`tests/unit/`): una batería por regla de negocio del dominio.
  - **Integración** (`tests/integration/`): rutas web con una base de datos temporal y el reloj fijado
    (`tests/conftest.py`).
  - **E2E** (`tests/e2e/`): Playwright con un navegador real. Arranca la app de verdad en un puerto
    libre, con base de datos temporal y `FECHA_FIJA=2026-11-25`.

  Hoy son unos 580 tests más 25 E2E. Cada test cita en su nombre o docstring el id de la funcionalidad
  (`env-01`) y el código de PROTEUS (`CU-004`).
- **Cuándo se dispara.** Tests dirigidos mientras se programa; la batería completa en `make check`; los
  E2E en `make e2e`, cuando la funcionalidad toca la interfaz.

### Tests de arquitectura (`tests/unit/test_arquitectura.py`)
- **Qué hace.** Convierten restricciones de `CLAUDE.md` en errores. Comprueban tres cosas: la fecha del
  sistema solo en `app/clock.py` (restricción 4), el dominio no importa la capa web (restricción 3) y
  los colores y tipografías solo en `static/css/tokens.css` (restricción 6).
- **Cuándo se dispara.** En `make check` y en cada commit (pre-commit).

### Tests de las reglas escritas en texto (`tests/unit/test_harness.py`, `test_ahorro_contexto.py`)
- **Qué hace.** Las reglas del propio harness viven en archivos Markdown (comandos y subagentes), así que
  también se comprueban con tests. `test_harness.py` verifica que `/autonomo` no puede hacer `git
  reset`, `uv add` ni `--no-verify`; que su único push es el de `autonomo/*`; que el implementador no
  hace commit; que el cerrador usa el modelo pequeño; y que el verificador usa el mediano.
  `test_ahorro_contexto.py` verifica el archivado del Historial y que `docs/req/` está al día con
  `docs/requisitos.md`.
- **Cuándo se dispara.** En `make check`.

### Validador de trazabilidad (`scripts/check_trazabilidad.py`)
- **Qué hace.** Comprueba dos cosas:
  - Todo código de PROTEUS citado en tests y en el contrato existe en `docs/requisitos.md`. PROTEUS
    renumera, y una cita a un código que ya no existe es una referencia rota aunque los tests pasen.
  - Toda funcionalidad con `passes: true` tiene al menos un test que nombra su id.
- **Cuándo se dispara.** En `make check` y en el pre-commit.

### `make check`: la puerta de calidad
- **Qué hace.** Ejecuta en orden ruff (lint), formato, mypy estricto (tipos), pytest (con los tests de
  arquitectura y del harness) y los tres validadores: contrato, `PROGRESS.md` y trazabilidad. Si uno
  falla, se para.
- **Cuándo se dispara.** Al abrir y al cerrar una funcionalidad, lo ejecuta el verificador, lo ejecuta
  el orquestador antes de cada commit y lo ejecuta la CI.

### Hook de formato al editar (`.claude/hooks/format-on-edit.sh`)
- **Qué hace.** Cada vez que el agente edita un `.py` del proyecto, lo formatea, corrige lo trivial con
  ruff y, si queda algún error, se lo devuelve al momento (código de salida 2). Es la
  retroalimentación más rápida: el agente ve el error en la misma jugada en que lo comete.
- **Cómo.** Ignora archivos de fuera del proyecto (por ejemplo, el scratchpad) y lo que no sea `.py`.
- **Cuándo se dispara.** Después de cada `Edit`, `Write` o `MultiEdit`.

### Hook de git `pre-commit` (`.githooks/pre-commit`)
- **Qué hace.** En pocos segundos, antes de cada commit (de una persona o del agente), cancela el commit
  si entra un `.env` o una base de datos, si los `.py` del commit fallan en lint o formato, si fallan
  los tests de arquitectura o si falla alguno de los tres validadores. Lo lento (toda la batería de
  tests) se queda para `make check`.
- **Cómo.** Lo activa `setup` (`git config core.hooksPath .githooks`). Saltárselo con `--no-verify`
  está prohibido al agente; solo una persona lo hace, para un cambio de contrato aprobado.
- **Cuándo se dispara.** En cada `git commit`.

### Integración continua (`.github/workflows/check.yml`)
- **Qué hace.** En GitHub, en cada push a `main` y en cada pull request: clona el repo con todo el
  historial, instala `uv`, instala las dependencias congeladas y ejecuta `make check`.
- **Por qué importa.** Es la única comprobación que parte de un **clon limpio**: sin `.env`, sin datos y
  sin cachés. En el primer push detectó un error de orden de imports que en local quedaba oculto por la
  caché de ruff.
- **Cuándo se dispara.** Al hacer `git push` (lo hace siempre una persona, salvo la excepción del modo
  autónomo).

### La Definition of Done
Una funcionalidad está terminada solo si se cumplen las cuatro condiciones:
1. Cada paso tiene un test que nombra su id.
2. `make check` pasa.
3. Si toca la interfaz, hay un E2E y una captura comparada con Figma.
4. El verificador la aprueba.

Solo entonces `passes: true`. Reúne en una lista las piezas de esta sección.

---

## 6. Modo autónomo: varias funcionalidades sin supervisión

`/autonomo N` implementa las N siguientes funcionalidades pendientes sin preguntar nada. Es el mismo
ciclo que `/siguiente` + `/handoff`, pero repartido entre varios agentes para que ninguno acumule
demasiado contexto.

### El orquestador (`.claude/commands/autonomo.md`)
- **Qué hace.** Coordina, comprueba y confirma; no programa.
  1. Comprueba que el repo está limpio y `check` en verde.
  2. Prepara la cola de funcionalidades y crea la rama `autonomo/AAAA-MM-DD-HHMM`.
  3. Por cada funcionalidad: lanza al implementador, después al verificador (con hasta 3 rondas de
     corrección) y después al cerrador.
  4. **Comprueba por su cuenta** que el contrato solo cambió un `passes`, que `check` pasa y que no hay
     bloqueos.
  5. Hace el commit y confirma el cierre con `check-handoff.sh --quick`.

  Se detiene ante un bloqueo, tres rechazos o un fallo que persiste. Con el argumento `push`, sube
  **solo** la rama `autonomo/...`, una vez y al final.
- **Por qué el orquestador lanza a todos.** Un subagente no puede lanzar a otro.
- **Cuándo se dispara.** Lo lanza la persona con `/autonomo 3` o `/autonomo 3 push`.

### El implementador (`.claude/agents/implementador.md`)
- **Qué hace.** Implementa una funcionalidad con contexto limpio. Como nadie va a contestar, decide las
  dudas con reglas fijas:
  1. El contrato manda.
  2. Los requisitos y los ADR, por encima del Figma.
  3. Entre varias lecturas válidas, la más pequeña y conservadora.
  4. Lo que dependa de otra funcionalidad queda fuera.

  Escribe su plan en `docs/plans/auto/`, los tests en rojo, el código en verde y, al final del plan, un
  **informe** con todo lo que el cierre necesita. No marca `passes`, no hace commit y no lanza al
  verificador. Si choca con algo que no puede resolver sin romper una regla, escribe un **bloqueo** y
  termina.
- **Cuándo se dispara.** Lo lanza el orquestador, una vez por funcionalidad. Lo reanuda si el
  verificador rechaza.

### El cerrador (`.claude/agents/cerrador.md`)
- **Qué hace.** El cierre documental, barato a propósito (modelo pequeño, `haiku`). Lee **solo el
  plan** y:
  1. Marca `passes`.
  2. Actualiza `PROGRESS.md` y archiva el Historial.
  3. Marca el plan como cerrado.
  4. Deja el mensaje de commit en `var/autonomo/commit-msg.txt`.

  No ejecuta tests ni hace commit.
- **Por qué un agente nuevo.** Reanudar al implementador obligaría a reprocesar todo su historial, que
  es lo más caro.
- **Cuándo se dispara.** Lo lanza el orquestador cuando el verificador ha aprobado.

### La excepción en las reglas
`CLAUDE.md` dice que el agente pregunta ante cualquier duda, salvo en modo autónomo. Se está en ese modo
**solo** si se ejecutó `/autonomo` o el mensaje empieza por `MODO AUTÓNOMO ·`. Cada decisión tomada sin
confirmar queda escrita en el plan y en `PROGRESS.md` para que una persona la revise después. La fusión
con `main` siempre la hace una persona.

---

## 7. Ahorro de contexto (transversal)

No es un subsistema aparte, sino una forma de diseñar los anteriores. Cada sesión y cada subagente
cuestan tokens, y el coste se multiplica por funcionalidad.

| Medida | Dónde vive |
|---|---|
| Leer el requisito por código, no el documento entero (~17.000 → ~600 tokens) | `docs/req/`, `/siguiente`, implementador, verificador |
| Inyectar solo «Estado actual» y la última sesión | `progress-context.sh` |
| Historial con una sola entrada | `archivar_historial.py` + `check_progress.py` |
| Figma solo del área de contenido (el menú se repite en cada pantalla) | `/siguiente`, implementador |
| Tests completos una vez por fase, dirigidos mientras se programa | implementador, verificador, `--quick` |
| Informe en un archivo en vez de reanudar agentes | plan + cerrador |
| Modelo según la tarea (pequeño para documentar, mediano para verificar) | cabeceras `model:` |

**Una advertencia medida hoy.** «Estado actual» ha vuelto a crecer hasta unos 21 KB, porque el cerrador
acumula «Antes: …» y pistas de cada funcionalidad en lugar de reescribirlas. El hook de inicio inyecta
ahora unos 23 KB (~5.800 tokens), cuando el objetivo eran ~2.200. Ningún validador lo detecta, porque
`check_progress.py` comprueba la estructura, no el tamaño.

---

## Caso de uso: una sesión normal, de principio a fin

**Situación.** Las 24 funcionalidades reales ya están cerradas, así que el ejemplo usa una funcionalidad
**ficticia**, añadida al contrato por una persona mediante una propuesta: `inf-01`, «Informe mensual de
consumo». Sus códigos de PROTEUS, CU-020 y REGN-021, también son inventados para el ejemplo. La persona abre Claude Code en la carpeta del proyecto por la mañana.
Ayer cerró la sesión con prisa y se dejó un archivo sin commit.

**1. Arranque: el agente sabe dónde está sin preguntar.**
Al abrir la sesión, Claude Code carga `CLAUDE.md` y lanza los dos **hooks SessionStart**:
- `env-context.sh` ejecuta `doctor`. Todo está OK, salvo dos avisos: PROTEUS no responde (está cerrado)
  y no hay `make` (se usará `tasks.py`).
- `progress-context.sh` guarda el commit actual en `session-start-sha` y encuentra
  `.claude/state/handoff-warning`, que ayer dejó el **hook SessionEnd**: «Hay cambios sin commit». Lo
  muestra arriba del todo y lo borra.
- Después inyecta «Estado actual» (siguiente paso: `inf-01`), la última sesión, el contrato (24/25) y
  los últimos commits.

El agente, antes de hacer nada, ya sabe qué es el sistema, que hay un cabo suelto y qué toca.

**2. La persona escribe `/siguiente`.**
El comando ejecuta `git status`: ve el archivo de ayer y se detiene, porque la precondición es un repo
limpio. La persona lo revisa y hace commit. El **hook pre-commit** comprueba en segundos que no entra
ningún `.env`, el lint, los tests de arquitectura y los validadores, y deja pasar el commit. Se vuelve a
lanzar `/siguiente`:
- `check` en verde, sin bloqueos y nada en curso.
- Elige `inf-01` y muestra sus pasos.
- Lee **solo** `docs/req/CU-020.md` y `docs/req/REGN-021.md` (no los 67 KB de requisitos), el ADR que
  le afecta, la sección de su pantalla en `docs/analisis.md` y el nodo de Figma que indica `docs/ui.md`,
  solo el frame `Contenido`.
- Encuentra una duda: el requisito no dice si el mes cuenta los envases retirados. No la supone
  (restricción 1): **pregunta**. La persona responde y el agente propone registrarlo como decisión.
- Presenta la tabla de tests: paso `inf-01` 1 → `test_inf_01_suma_consumo_del_mes (CU-020)` →
  «noviembre con 3 envases abiertos → total 3» → `tests/unit/test_informe.py` → `app/domain/informe.py`.
- **Espera el OK.** La persona lo da, y el agente marca `inf-01` como «En curso» en `PROGRESS.md`.

**3. Implementación: la retroalimentación es inmediata.**
- El agente escribe los tests y los ejecuta: fallan (rojo), como debe ser.
- Escribe `app/domain/informe.py`. Cada vez que guarda, el **hook PostToolUse** lo formatea con ruff.
  En una edición se deja un import sin usar: el hook lo corrige solo. En otra usa una variable no
  definida: el hook devuelve el error al instante y el agente lo arregla en el mismo turno.
- Por costumbre, escribe `date.today()` para saber el mes actual. No lo detecta el hook, sino el **test
  de arquitectura**, al ejecutar la batería: «hoy solo desde el reloj». Lo cambia por `reloj.hoy()`.
- Añade la ruta y la plantilla usando solo colores de `tokens.css`, y escribe un E2E en `tests/e2e/`
  que abre la pantalla en Chromium con la fecha fijada al 25/11/2026.
- Ejecuta `make check` (con `tasks.py`) y `make e2e` una vez al final: verde. Guarda una captura y la
  compara con el nodo de Figma.

**4. Verificación independiente.**
El agente lanza el **subagente `verificador`** con `inf-01`. En su contexto limpio, sin poder editar:
- Lee los pasos y los dos archivos de `docs/req/`.
- Busca en `tests/` los tests que nombran `inf-01` y comprueba que cada uno usa los datos del paso.
- Ejecuta `check` y `e2e` y revisa el diff.

Devuelve `RECHAZADO`: el paso 3 (mes sin consumo → mensaje «Sin consumo») solo comprueba el código 200,
no el texto. El agente refuerza el test y vuelve a lanzarlo: `APROBADO`.

**5. Cierre con `/handoff`.**
La persona escribe `/handoff`:
1. `make check` en verde.
2. `passes: true` en `inf-01`. Es lo único que cambia en el contrato, como exige el guardián.
3. Reescribe «Estado actual»: nada en curso, 25/25, siguiente paso. Añade la decisión sobre los
   retirados a «Decisiones vigentes» y la entrada del día al Historial, y ejecuta
   `archivar_historial.py`, que mueve la de ayer a `docs/historial.md`.
4. Hace commit de código, tests, `PROGRESS.md` y `feature_list.json`:
   `inf-01: informe mensual de consumo (CU-020, REGN-021)`. El **pre-commit** vuelve a pasar.
5. `check-handoff.sh`: nada sin commit; hay commits desde `session-start-sha` y `PROGRESS.md` cambió;
   ni depuración ni `print(` en `app/`; `check` en verde. Responde **«Cierre completo»**.
6. El agente resume en dos líneas y recuerda que el push lo hace la persona.

**6. Salida y subida.**
- La persona cierra Claude Code. El **hook SessionEnd** ejecuta `check-handoff.sh --quick`; como todo
  está bien, no deja ningún aviso. La próxima sesión empezará limpia.
- La persona hace `git push`. En GitHub, la **CI** clona el repo desde cero y ejecuta `make check`. Si
  algo dependiera de una caché o de un archivo local, fallaría aquí, y el log del paso «make check»
  diría qué.

**Variante sin supervisión.** Si la persona hubiera escrito `/autonomo 1`, nadie habría preguntado:
- El **orquestador** crea la rama `autonomo/…` y lanza al **implementador**.
- El implementador habría resuelto la duda de los retirados con la regla «la lectura más pequeña y
  conservadora» y la habría dejado escrita en `docs/plans/auto/…-inf-01.md` y en «Preguntas para el
  equipo».
- El orquestador lanza al **verificador** y, cuando aprueba, al **cerrador**, que documenta leyendo
  solo el plan.
- El orquestador comprueba el contrato y `check`, hace el commit (con el mismo pre-commit) y termina con
  una tabla de resultados. La persona revisa las decisiones y fusiona la rama con `main`.
