# Guía para crear el harness de un proyecto nuevo

Guion para que una sesión de Claude Code monte, en un proyecto cualquiera, un *harness* como el de este
prototipo: la infraestructura fuera del modelo (instrucciones, herramientas, entorno, estado y
verificación) que hace que el trabajo de un agente sea fiable y continuo entre sesiones.

**Cómo usarlo:** abre una sesión nueva en la carpeta del proyecto, en modo plan, y pega la sección
[«Prompt de arranque»](#prompt-de-arranque) junto con los enlaces o archivos de tus requisitos y tu
diseño. El resto del documento es la referencia que esa sesión debe seguir. Nada de aquí es obligatorio
para todos los proyectos: la sección [«Adaptar al proyecto»](#adaptar-al-proyecto) dice qué quitar.

---

## 1. Principios

Todas las decisiones del harness salen de estos principios. Cuando una pieza no encaje en un proyecto,
quítala o cámbiala, pero sin romper ninguno de ellos.

1. **El repositorio es la especificación.** Lo que no está en el repo no existe para el agente. Si los
   requisitos o el diseño viven en otra herramienta, el repo guarda una copia exportada y regenerable.
2. **Una funcionalidad a la vez (WIP = 1).** Se termina y verifica una antes de empezar la siguiente.
3. **Prueba de arranque en frío.** Una sesión nueva, leyendo solo el repo, debe saber qué es el sistema,
   cómo se ejecuta, cómo se verifica y qué toca hacer.
4. **Verificación por máquina, no por confianza.** Toda regla que pueda comprobarse con código se
   comprueba con código. Una regla solo escrita depende de que el agente se acuerde.
5. **El agente propone, el humano decide.** El contrato de funcionalidades, los permisos del agente y
   las publicaciones (push, cambios en documentos de otros) los aprueba una persona.
6. **Sin requisitos inventados.** Si algo es ambiguo, se pregunta y la respuesta se registra como
   decisión (ADR), no se supone.
7. **El contexto es un presupuesto.** Cada sesión, cada subagente y cada lectura cuestan tokens, y el
   coste se multiplica (sesiones por funcionalidad × contexto fijo × tests repetidos). Las medidas de
   la [sección 7](#7-medidas-de-optimización-de-tokens) se diseñan desde el principio, no cuando el
   gasto se dispara; y se mide antes de optimizar.

---

## 2. Proceso en fases

### Fase 0 · Descubrimiento (antes de escribir nada)

1. **Lee las fuentes**: requisitos (casos de uso, reglas de negocio, requisitos no funcionales,
   restricciones), modelo de datos, diseño de interfaz y los apuntes o normas del equipo si existen.
2. **Haz un inventario del entorno real**: sistema operativo, qué herramientas hay instaladas (`make`,
   `jq`, gestor de paquetes, runtimes), si la carpeta es un repo git y si tiene remoto. No supongas
   Linux ni `make`.
3. **Pregunta al usuario** solo lo que cambia el plan, con opciones y una recomendada:
   - Stack (un único runtime si es posible: menos piezas en el harness).
   - Alcance del MVP (núcleo pequeño frente a todo).
   - Dónde viven las fuentes de verdad (repo, herramienta de requisitos, diseño) y si cambian.
   - Git local o con remoto (con remoto, añade CI).
   - Tamaño del equipo (con varias personas, añade el hook de pre-commit).
4. **Detecta incoherencias** en la especificación (plazos distintos para lo mismo, entidades que el
   modelo no tiene, reglas que se contradicen). Lístalas como preguntas; no las resuelvas tú.

### Fase 1 · Plan y aprobación

Escribe un plan con dos partes y pide aprobación antes de construir:

- **Arquitectura**: capas, carpetas, modelo de datos, qué queda dentro y fuera del MVP, cada decisión
  con su justificación en los requisitos.
- **Harness**: por cada subsistema, qué piezas se añaden y **qué se descarta y por qué** (por ejemplo,
  «sin Docker: un solo proceso con SQLite»). Lo descartado también es una decisión.

### Fase 2 · Construcción por subsistemas

Sigue el orden de la sección 3. Tras cada bloque, ejecuta lo que hayas creado. Haz commits atómicos.

### Fase 3 · Verificación del harness

Pasa la lista de la sección 4 **provocando cada fallo a propósito**. Que algo pase no prueba que
funcione: hay que ver que falla cuando debe.

### Fase 4 · Revisión del contrato y de la especificación

Revisa con el usuario la lista de funcionalidades (sección 3.4) y las incoherencias detectadas. Lo que
decida se registra en ADR y, si las fuentes son externas, se corrige también allí.

---

## 3. Qué construir, subsistema por subsistema

### 3.1 Instrucciones

| Pieza | Contenido | Notas |
|---|---|---|
| `CLAUDE.md` | Propósito (2-3 líneas), stack con versiones, tabla de comandos, «dónde está cada cosa», restricciones duras (máx. ~12), Definition of Done, continuidad entre sesiones | 50-200 líneas. Enlaza, no copia. Marca junto a cada restricción qué test la comprueba. |
| `docs/requisitos.md` | Copia de los requisitos con sus códigos originales | Si salen de una herramienta externa, genera el archivo con un script exportador y pon «no editar a mano» en la cabecera. **Optimización:** que los agentes no lo lean entero (≈17.000 tokens en este proyecto): divídelo en un archivo por código (§7.1). |
| `docs/arquitectura.md` | Capas, carpetas, modelo de datos, algoritmos clave | Lo que el agente necesita para saber dónde va cada cosa. |
| `docs/ui.md` | Pantalla → nodo o archivo de diseño → ruta → casos de uso; tokens de diseño | Solo si hay interfaz. Evita que el agente lea el diseño entero. |
| `docs/decisiones/ADR-NNN-*.md` | Contexto, decisión, alternativas descartadas, consecuencias | Uno por decisión. Incluye las respuestas del usuario a las incoherencias. |
| `docs/plans/README.md` | Cuándo escribir un plan y cómo marcarlo «en ejecución» | Git no guarda carpetas vacías: sin este archivo la carpeta no existe al clonar. |
| `docs/propuestas/` | Propuestas de cambio del contrato en formato antes → después | Ver 3.4. |
| `docs/req/` | Un archivo por caso de uso y por regla o requisito (`CU-011.md`, `REGN-014.md`…) y un `INDICE.md` | **Derivado** de `docs/requisitos.md` con un script; un test comprueba que está al día. Es lo que leen los agentes (§7.1). |
| `docs/historial.md` | Entradas antiguas del historial de sesiones | Lo llena un script al cerrar; no se carga al iniciar la sesión (§7.2). |
| `informes/` | Documentos para personas (equipo, profesorado) | Fuera de `docs/` para no mezclarlos con lo que lee el agente. |

**Restricciones duras típicas** (adáptalas): no inventar requisitos; citar el código del requisito en
tests y commits; reglas de negocio solo en la capa de dominio; la fecha y la hora solo a través de un
reloj inyectable; estilos solo desde los tokens; dependencias con lockfile congelado; qué queda fuera del
MVP; no escribir en fuentes externas sin permiso; no `git push` ni `--no-verify`; WIP = 1.

### 3.2 Herramientas

- **Comandos empaquetados** (`Makefile` o equivalente): `setup`, `doctor`, `test`, `check`, `e2e`,
  `run`, `seed`. Salida concisa, códigos de salida correctos y errores accionables («falta `.env`: copia
  `.env.example`»). `check` es exactamente lo que ejecuta la CI.
- **Equivalente sin `make`** (`scripts/tasks.py` o similar) si alguien del equipo usa Windows. Mantén
  las dos listas de tareas idénticas; un test o el `check` puede comparar ambas (en este proyecto no se
  automatizó: la paridad se revisa a mano y es la CI, en Linux, la única que ejecuta el `Makefile`).
  En Windows, `tasks.py` debe preferir el `bash.exe` de Git for Windows al de WSL.
- **Permisos** (`.claude/settings.json`):
  - `allow`: comandos oficiales del proyecto (`make *`, `uv run *`, `uv sync --frozen*`,
    `bash scripts/*`), lecturas de git (`status`, `diff`, `log`, `show`), lecturas de herramientas
    externas (las de solo lectura del MCP de requisitos) y `git add*` / `git commit*`.
  - `ask`: añadir, quitar o rebloquear dependencias (`uv add`, `uv remove`, `uv lock`) y escrituras en
    herramientas externas (crear, modificar, mover o trazar artefactos).
  - `deny`: `git commit --no-verify` y `-n`, `git reset --hard`, `rm -rf`, leer `.env`, borrados en
    herramientas externas y el modo de saltarse el validador del contrato
    (`check_feature_list.py --permitir-cambios`).
  - **`git commit` en `allow`, no en `ask`.** Empezó en `ask`, pero con el modo autónomo cada commit
    paraba la tanda a esperar un clic. La barrera real del commit no es el permiso sino el hook
    `pre-commit` (3.5), y saltárselo (`--no-verify`, `-n`) sigue en `deny`. Si no usas el modo
    autónomo, puedes dejarlo en `ask`.
  - **`git push`.** Empieza en `deny` (`Bash(git push*)`). Si activas la subida del modo autónomo
    (§3.6), la persona lo saca de `deny` y añade a `allow` solo `Bash(git push -u origin autonomo/*)`.
    Así queda en este proyecto: cualquier otro `git push` cae en el comportamiento por defecto (se
    pregunta) y la restricción dura de `CLAUDE.md` prohíbe al agente pedirlo.
- **MCP**: solo los que el proyecto necesite. El servidor de un proyecto va en `.mcp.json`; los
  conectores personales, no.
- **Subagente verificador** (`.claude/agents/verificador.md`): sin Edit ni Write; recibe el id de una
  funcionalidad y dictamina si cumple la Definition of Done, paso por paso, con un formato fijo. Ejecuta `check` y `e2e` una sola vez y lee solo lo que la funcionalidad cita. **Optimización:** modelo de nivel medio declarado en su cabecera (`model:`), no el más caro; no se abarata más sin medir, porque es la barrera de calidad (§7.7).
- **Comandos propios**: `/siguiente` para abrir una funcionalidad y `/handoff` para cerrarla (3.4). Opcional: `/autonomo N` para implementar varias sin intervención (§3.6).

### 3.3 Entorno

- **Versiones fijadas**: archivo de versión del runtime y lockfile. Instalar siempre en modo congelado
  (`uv sync --frozen`, `npm ci`). Con más de un runtime, un gestor tipo `mise`.
- **`scripts/setup.sh`** idempotente: dependencias, navegadores de los E2E, `.env` desde
  `.env.example` (sin pisar el existente), base de datos con datos de demostración, activación del hook
  de git. Ejecutarlo dos veces no debe romper nada.
- **`scripts/check-env.sh`** (`make doctor`), rápido, con `OK` / `AVISO` / `ERROR` y el arreglo de cada
  fallo. Comprueba: runtime y versión, lockfile sincronizado, `.env`, base de datos, navegador de los E2E,
  hook de git activo, si hay `make` (si no, recuerda el equivalente), **deriva de las fuentes externas**
  (rama de la herramienta de requisitos por detrás de la principal, cambios sin subir, copia en `docs/`
  más antigua que la fuente) y si el servidor MCP de la fuente responde. Solo los fallos que impiden
  trabajar son ERROR; todo lo externo es AVISO, porque el producto no depende de ello. La ruta del repo
  de requisitos sale de `.env` o, si está vacía, de la configuración local de la herramienta.
- **`.env.example`** versionado y `.env` ignorado.
- **`.gitignore` y `.gitattributes`**: ignora entorno, datos y estado del harness (`.claude/state/`,
  `settings.local.json`); fuerza finales de línea LF, porque los scripts bash fallan con CRLF.
- **Dependencias no deterministas inyectables**: si el dominio depende de la fecha, de la aleatoriedad o
  de servicios externos, inyéctalos (un reloj fijable, una interfaz con una implementación de prueba). Sin
  eso, los tests pasan hoy y fallan mañana.
- **Contenedores, devcontainer, sandbox y worktrees**: solo si el proyecto los justifica (varios
  servicios, agentes en paralelo, necesidad de aislar). Si no, regístralo como descartado.

### 3.4 Estado

- **`feature_list.json`** (el contrato): lista de funcionalidades con `id` (`area-NN`), `description`,
  `steps` (comportamiento observable, con datos y resultado) y `passes`. Genéralo con este prompt y
  **revísalo con el usuario antes de fijarlo**:

  > Lee `docs/requisitos.md` y el código existente. Propón `feature_list.json`: cada funcionalidad
  > completable y verificable en una sesión (divide las grandes); cada paso describe entrada → resultado
  > esperado, convertible en test, con cifras concretas; incluye errores y casos límite; sin detalles de
  > implementación; ids con prefijo de área, **ordenados por dependencias reales** (ningún paso puede
  > usar una pantalla o un dato que aparece en una funcionalidad posterior); todas con `passes: false`;
  > lo ambiguo, como pregunta al final.

  En la revisión, comprueba sobre todo el orden: es el error más frecuente.
- **`scripts/check_feature_list.py`** en `make check`: valida el esquema y, comparando con `HEAD`, falla
  si se añade, borra o reescribe una funcionalidad; solo deja cambiar `passes`. Un modo
  `--permitir-cambios` (prohibido al agente) sirve para los cambios aprobados por una persona.
- **Propuestas de cambio del contrato** en `docs/propuestas/contrato-AAAA-MM-DD.md`, con cada paso ❌
  antes / ✅ después y el motivo. Un script que nadie lee no es una propuesta revisable.
- **`PROGRESS.md`** con un comentario de cabecera (reglas de escritura) y estas secciones: Estado actual
  (en curso, estado del repo, siguiente paso con archivos concretos, bloqueos, pendiente de aplicar,
  preguntas para el equipo), Decisiones vigentes, Descartado, Historial (lo más reciente arriba). Reglas:
  hechos y no narrativa, concreto, honesto con lo que no pasa, sin repetir el diff. **Optimización (§7.2):** el archivo lo lee entero cada sesión y cada subagente, así que debe seguir pequeño: el Historial conserva **una sola entrada** (la última) y las anteriores se mueven a `docs/historial.md` con un script; «Decisiones vigentes» y «Descartado» se consultan con Grep cuando hacen falta, no se inyectan al iniciar.
- **`scripts/check_progress.py`** en `make check`: títulos presentes y en orden, campos del estado,
  comentario cerrado. Los hooks recortan el archivo por sus títulos: si uno desaparece, las sesiones
  nuevas dejan de recibir el estado sin que nada falle. Exige también que el Historial tenga una sola entrada: así archivar no depende de que alguien se acuerde.
- **Hooks de sesión** (`.claude/hooks/`, registrados en `settings.json`):
  - SessionStart (`startup|clear|compact`), dos scripts: `env-context.sh` (la salida de `doctor`) y
    `progress-context.sh`, que (1) guarda el commit de inicio en `.claude/state/session-start-sha`
    salvo al compactar (es la misma sesión), (2) muestra y borra el aviso que dejó SessionEnd,
    (3) inyecta «Estado actual» y la última sesión de `PROGRESS.md`, (4) lista los planes con
    `- **Estado:** en ejecución`, (5) la primera línea del validador del contrato y los 10 últimos
    commits. Siempre `exit 0`, porque si no la salida no llega al agente. El JSON de entrada se lee
    con Python, no con `jq` (no existe en Windows). **Inyecta solo «Estado actual» y la última sesión**, nunca «Decisiones vigentes» ni «Descartado» (en este proyecto eran, con «Estado actual», ~5.700 tokens por sesión, la mayoría sin hacer falta).
  - SessionEnd: ejecuta el comprobador de cierre en modo rápido y, si falla, deja un aviso que el hook
    de inicio mostrará en la siguiente sesión.
- **`/handoff`** (`.claude/commands/handoff.md`) y **`scripts/check-handoff.sh`**: cierre de sesión con
  `make check`, actualización de `passes` solo para lo verificado, reescritura de `PROGRESS.md`, commit
  conjunto y comprobación final hasta «Cierre completo»: nada sin commit; si hubo commits desde
  `session-start-sha`, que `PROGRESS.md` haya cambiado; sin código de depuración en el diff
  (`breakpoint()`, `pdb.set_trace`, `console.log`, `debugger`) y sin `print(` en `app/`; y `make check`
  (o `tasks.py check` si no hay `make`). Incluye archivar el Historial con el script.
  `check-handoff.sh --quick` (sin repetir `make check`) para quien ya lo ejecutó y para SessionEnd.
- **`/siguiente`** (`.claude/commands/siguiente.md`): apertura de una funcionalidad. Comprueba
  precondiciones, retoma la que esté en curso, lee solo el contexto que la funcionalidad cita, pregunta
  dudas, propone una tabla paso → test → archivo y espera el OK antes de programar. Un hook de inicio no
  puede hacer esto: solo inyecta texto y no puede preguntar ni esperar. Lee los requisitos por código (`docs/req/`) y el diseño solo por su frame de contenido (§7.1, §7.4).

### 3.5 Retroalimentación y verificación

- **Pirámide de tests**: unitarios del dominio (una batería por regla de negocio), integración de rutas,
  E2E de navegador por pantalla. Los E2E arrancan la aplicación real con datos temporales y el reloj
  fijado.
- **Definition of Done**: cada paso de la funcionalidad tiene un test que nombra su id; `make check` en
  verde; E2E si toca la interfaz; visto bueno del verificador.
- **Tests de arquitectura**: un test por restricción dura comprobable leyendo el código (por ejemplo:
  nada de fecha del sistema fuera del reloj; el dominio no importa la capa web; sin colores fuera de los
  tokens). Cada test cita su restricción.
- **Validador de trazabilidad** en `make check`: todo código de requisito citado en tests y contrato
  existe en `docs/requisitos.md`, y toda funcionalidad con `passes: true` tiene tests con su id. Detecta
  las referencias rotas cuando la fuente renumera.
- **Hook de git pre-commit** (`.githooks/pre-commit`, activado con `git config core.hooksPath
  .githooks` en `setup`): en pocos segundos comprueba que no se cuelan secretos ni bases de datos, lint
  y formato de lo que entra en el commit, tests de arquitectura y validadores. Lo lento se queda en
  `make check`.
- **Hook PostToolUse** (`Edit|Write|MultiEdit`): formatea el archivo editado, corrige lo trivial y
  devuelve al agente los errores que queden (código de salida 2). **Limítalo a archivos dentro del
  proyecto** (compara rutas normalizadas con `realpath`/`normcase`) y a los lenguajes que sepa tratar
  (aquí, solo `.py`: `ruff format` + `ruff check --fix`, con `uv run --no-sync` para que sea rápido).
- **Tests de las reglas que viven en texto**: lo que define un comando o un subagente (qué herramientas
  puede usar, que no hace `git push`, que no se salta el hook) se comprueba con un test que lee esos
  archivos. Una regla solo escrita depende de que el agente la lea (principio 4).
- **Test de derivados al día**: todo archivo generado a partir de otro (`docs/req/` desde
  `docs/requisitos.md`) tiene un test que falla si se desfasa. Sin él, los agentes leerían copias
  viejas sin que nada avise.
- **CI** con remoto (`.github/workflows/check.yml`): en cada push a `main` y en cada pull request,
  `checkout` con `fetch-depth: 0` (el guardián del contrato compara con commits anteriores), instalar
  el gestor (`astral-sh/setup-uv`), dependencias congeladas y `make check`. Es la única comprobación
  que parte de un **clon limpio**: sin `.env`, sin `var/`, sin cachés. Por eso puede fallar lo que en
  local pasa (§6, «Las cachés locales esconden errores»).

### 3.6 Modo autónomo (opcional)

Solo si el usuario quiere trabajo sin supervisión. Es un comando de Claude más (`/autonomo N`), no un
script externo, y funciona así:

| Pieza | Papel |
|---|---|
| `.claude/commands/autonomo.md` (orquestador) | Prepara la cola (las N primeras con `passes: false`), crea la rama `autonomo/AAAA-MM-DD-HHMM`, lanza a los demás por funcionalidad, **comprueba por su cuenta** (el contrato solo cambia un `passes`, `check` en verde, sin bloqueos), hace el commit con el hook de git y se detiene ante un bloqueo, 3 rechazos del verificador o un fallo que persiste. |
| `.claude/agents/implementador.md` | Contexto limpio por funcionalidad. Decide las dudas con reglas fijas (el contrato manda; requisitos y ADR por encima del diseño; la lectura más pequeña y conservadora; lo que depende de otra funcionalidad queda fuera), escribe su plan en `docs/plans/auto/`, tests en rojo, código en verde y un **informe dentro del plan**. No marca `passes` ni hace commit. |
| `verificador` | Lo lanza el orquestador, no el implementador. |
| `.claude/agents/cerrador.md` (`model: haiku`) | Cierre documental: `passes`, PROGRESS.md, archivar el historial, mensaje de commit, **leyendo solo el plan**. No ejecuta tests. |

Decisiones de diseño que conviene repetir:

- **Un subagente no puede lanzar a otro**, por eso el orquestador lanza al verificador y al cerrador.
- **El commit lo hace el orquestador.** Probado: en modo sin interfaz (`claude -p`) las reglas `ask` de
  `settings.json` no se pueden contestar y ganan a `--allowedTools`; la alternativa
  `--dangerously-skip-permissions` se salta también las reglas `deny`. Un script externo que lanzara
  `claude -p` por funcionalidad se descartó por esto.
- **Excepciones explícitas en `CLAUDE.md`**: «no preguntar» (restricción de no inventar requisitos) solo
  rige si el mensaje empieza por un marcador (`MODO AUTÓNOMO ·`) o se ejecutó el comando; en cualquier
  otro caso el agente sigue preguntando. Cada decisión sin confirmar queda por escrito (plan + «Preguntas
  para el equipo») para que la revise una persona después.
- **Subir los commits (`/autonomo N push`)** es una autorización expresa del usuario: un único
  `git push -u origin <rama autonomo/…>` al final, nunca `--force`, `main` ni otra rama. La regla `deny`
  de `git push*` gana siempre, así que el usuario debe cambiar sus permisos él mismo: quitar `git push*`
  de `deny` y permitir solo `git push -u origin autonomo/*`. El agente no toca sus propios permisos.
  Sin remoto (`git remote -v` vacío), el orquestador informa y no sube nada.
- **Lo que declara el orquestador** (`allowed-tools` de `autonomo.md`): lectura y edición, `Agent` y
  `SendMessage` (lanzar y reanudar subagentes), los comandos del proyecto, `git switch -c autonomo/*`,
  `git add`/`git commit`, el push de la rama `autonomo/*`, el MCP de diseño y una descarga acotada
  (`curl … -o static/*`) para los recursos de la interfaz. Nada de `git reset`, `uv add`, `rm` ni
  `--no-verify`.
- **El mensaje de commit viaja por archivo**: el cerrador escribe `var/autonomo/commit-msg.txt` (sin
  atribución); el orquestador añade la línea `Co-Authored-By`, lo guarda como `commit-final.txt` y hace
  `git commit -F`. `var/` está ignorado, así que no ensucia el árbol.
- **Verificación** (`tests/unit/test_harness.py`): un test lee el comando y los agentes y comprueba que
  no permiten `git push*`, `git reset`, `uv add`, `rm` ni `--no-verify`; que el único push permitido es
  el de la rama `autonomo/*` y exige el argumento `push`; que el orquestador declara `Agent`,
  `SendMessage`, `git add` y `git commit`; que el implementador no confirma ni lanza al verificador;
  que el cerrador usa `model: haiku` y no ejecuta `check`; que el verificador usa `model: sonnet`; que
  el cierre usa un cerrador **nuevo** y `--quick`; y que `CLAUDE.md` define el marcador del modo.
- **Trampa**: `git add -A` también mete lo que la persona haya editado a la vez (por ejemplo
  `settings.json`). Si trabaja en paralelo, añade rutas explícitas.

---

## 4. Verificación del harness

Marca cada punto solo después de verlo funcionar. Los marcados con ⚠ se prueban provocando el fallo.

- [ ] `setup` dos veces seguidas sin errores; no pisa `.env`.
- [ ] `doctor` sale con 0 y avisa de lo opcional que falta.
- [ ] `make check` en verde. ⚠ Con un test roto, falla.
- [ ] `make e2e` en verde con la app real.
- [ ] ⚠ El guardián del contrato rechaza editar una descripción y borrar una funcionalidad, y acepta
      cambiar solo `passes`.
- [ ] ⚠ `check_progress.py` detecta un título borrado y un comentario sin cerrar.
- [ ] ⚠ Los tests de arquitectura detectan una infracción de cada restricción.
- [ ] ⚠ La trazabilidad detecta un código de requisito inexistente.
- [ ] ⚠ El pre-commit cancela un commit con una base de datos o un `.env`.
- [ ] ⚠ El hook PostToolUse devuelve un error que no se puede autocorregir, e ignora archivos de fuera
      del proyecto.
- [ ] Los hooks de inicio inyectan el estado (simulados y, después, en una sesión real).
- [ ] ⚠ Salir con cambios sin commit deja el aviso para la siguiente sesión.
- [ ] `/handoff` termina en «Cierre completo».
- [ ] Paridad entre el `Makefile`, el equivalente sin `make` y la tabla de comandos de `CLAUDE.md`.
- [ ] ⚠ `check_progress.py` falla con dos entradas de Historial, y `archivar_historial.py` las deja en una
      sin perder ninguna (idempotente).
- [ ] ⚠ El test de derivados falla si se cambia `docs/requisitos.md` sin regenerar `docs/req/`.
- [ ] Lo que inyecta el hook de inicio, medido en bytes, cabe en ~2.500 tokens. **Vuelve a medirlo
      tras varias funcionalidades**, no solo al montar el harness (§7.2: aquí se pasó de ~2.200 a ~5.800).
- [ ] `make check` pasa en un **clon limpio** (o con `ruff … --no-cache` y sin `.env` ni `var/`), igual
      que en la CI, antes del primer push.
- [ ] Si hay modo autónomo: `/autonomo 1` en una rama de prueba termina en «Cierre completo»; los tests de
      las reglas en texto pasan; el push no funciona sin el argumento ni sin el cambio de permisos.
- [ ] **Medir antes y después** de la primera funcionalidad real (`/usage`): sin esa cifra, la
      optimización es una suposición.
- [ ] **Prueba de arranque en frío** en una sesión nueva, idealmente con otro modelo: ¿qué es el
      sistema, cómo se ejecuta, cómo se verifica y qué toca ahora?

---

## 5. Adaptar al proyecto

| Si el proyecto… | Entonces |
|---|---|
| No tiene interfaz | Quita `docs/ui.md`, tokens, E2E de navegador y la restricción de estilos. |
| No depende de la fecha ni de servicios externos | No hace falta el reloj ni las interfaces de prueba. |
| Tiene los requisitos solo en el repo | Quita el exportador y la detección de deriva. |
| Tiene requisitos o diseño en herramientas externas | Exportador a `docs/`, deriva en `doctor`, permisos `ask` para escribir en ellas y `deny` para borrar. |
| Es de una sola persona | El pre-commit es opcional; la CI sigue siendo útil si hay remoto. |
| Tiene varios runtimes | Un gestor de versiones único (`mise`) y un `check` por runtime dentro del mismo `make check`. |
| Tiene varios servicios (BD, colas) | Docker Compose con healthchecks y `doctor` comprobando que responden. |
| Va a usar agentes en paralelo | Worktrees y puertos parametrizados por worktree. |
| No tiene git todavía | `git init` es el primer paso: el estado, el pre-commit y el cierre dependen de él. |
| No quiere trabajo sin supervisión | Quita 3.6 (`/autonomo`, `implementador`, `cerrador`) y sus tests; `/siguiente` y `/handoff` bastan. |
| Los requisitos caben en ~3.000 tokens | No hace falta dividirlos por código (§7.1). |
| Tiene una sola persona y sesiones cortas | El archivado del historial sigue valiendo: PROGRESS.md crece igual. |

---

## 6. Trampas conocidas

- **Windows**: no trae `make` ni `jq`; los scripts deben lanzarse con `bash` explícito porque el
  *shebang* no basta; `cygpath` y las barras invertidas rompen comillas en las pruebas con JSON
  (constrúyelo con Python). La consola no es UTF-8: reconfigura la salida en los scripts.
- **Finales de línea**: sin `.gitattributes` con `eol=lf`, git guarda los `.sh` en CRLF y bash falla.
- **No busques títulos de Markdown por texto** al reescribir `PROGRESS.md`: si el comentario de cabecera
  menciona el título, el script corta por el sitio equivocado. Busca la línea exacta.
- **`git diff` no muestra lo que ya está en un commit**: para saber si un cambio está aplicado, mira
  `git log` o el contenido.
- **Fuentes externas desfasadas**: antes de escribir en una herramienta externa con su propio repo,
  comprueba que la rama está al día con la principal.
- **Las herramientas externas renumeran**: por eso los tests citan códigos y la trazabilidad los
  valida.
- **Las cachés se borran**: los navegadores de los E2E pueden desaparecer; `doctor` debe comprobarlos.
- **Controles de permisos del agente**: pueden bloquear con razón el commit de los permisos del propio
  agente, los cambios del contrato o la edición de documentos de otros. No los rodees: prepara el cambio y
  deja que lo aplique la persona.
- **Los documentos generados no se editan a mano**: se cambia la fuente y se regenera.
- **Un hook que actúa sobre todo lo que el agente escribe** debe filtrar por la carpeta del proyecto.
- **Sin interfaz no hay a quién preguntar**: las reglas `ask` se deniegan en `claude -p`, y `deny` gana
  a `allow` y a las herramientas permitidas por la línea de órdenes.
- **Un subagente no lanza subagentes**: diseña el reparto de modo que el orquestador lance a todos.
- **Reanudar un agente reprocesa todo su historial** en cada turno: para una tarea corta posterior,
  lanza uno nuevo que lea un artefacto (el plan), no el contexto acumulado.
- **Midió quien optimizó**: un diagnóstico sin medir se equivoca (aquí se creyó que el hook cargaba el
  Historial y cargaba otras secciones). Mide bytes de lo que carga cada sesión antes de decidir.
- **Los scripts que editan texto exacto se rompen** si un formateador o un hook cambia el texto entre
  medias; los heredocs con barras invertidas y comillas se corrompen. Escribe el script en un archivo y
  haz que falle en voz alta (`assert`) si no encuentra lo que busca.

- **Las cachés locales esconden errores**: aquí la CI falló en el primer push por un `I001` de ruff
  (imports sin ordenar) que en local no salía porque `.ruff_cache` daba el archivo por bueno. La CI
  parte de un clon limpio. Antes de subir, o cuando la CI falle en algo que en local pasa, repite el
  paso con `--no-cache` o en un clon limpio. Para leer el error, abre el job y el paso que falla: el
  resumen solo dice «exit code 2» (el de `make` cuando falla una línea de la receta).
- **«Estado actual» engorda aunque el Historial se archive**: con «conserva lo que ya hubiera; no borres
  nada anterior», el cerrador (modelo pequeño) fue encadenando «Antes: …» y «Pistas» de todas las
  funcionalidades. Tras 24 funcionalidades, «Estado actual» ocupaba 21 KB (~5.200 tokens) y
  `PROGRESS.md` 56 KB. Ningún validador lo detectó, porque `check_progress.py` comprueba estructura, no
  tamaño. **Recomendado para un harness nuevo (aquí no aplicado):** que `check_progress.py` falle si
  «Estado actual» supera un límite (p. ej. 4 KB), y que el cerrador **reescriba** el apartado (solo la
  funcionalidad recién cerrada y la siguiente) en lugar de acumular.
- **Avisos de versión en la CI**: GitHub avisa de que `actions/checkout@v4` y `astral-sh/setup-uv@v6`
  apuntan a Node.js 20 (obsoleto). No hace fallar el job, pero conviene subir de versión mayor cuando
  existan.
- **Los validadores tienen convenciones que el agente no adivina**: en una tanda autónoma el cierre
  falló dos veces por detalles que el implementador no podía saber (el validador de trazabilidad busca
  el id con guion en los tests; el comprobador de cierre prohíbe `print(` en `app/`). Escribe esas
  convenciones en las instrucciones del implementador y deja que el orquestador las compruebe por su
  cuenta antes del commit: así se detectan en el momento y no en la revisión.

---

## 7. Medidas de optimización de tokens

Diseñadas para aplicarse **desde el principio**. Todas salieron de medir un proyecto real de 24
funcionalidades con el harness completo (subagentes incluidos), donde el gasto se disparó. Referencias de
ese proyecto (tokens ≈ bytes ÷ 4): `CLAUDE.md` 1.900 · `PROGRESS.md` sin cuidar 10.700 · `feature_list.json`
5.700 · requisitos 16.800 · análisis 7.800 · una pantalla de diseño 30.000-60.000 caracteres.

**Por qué se dispara.** Cada funcionalidad abre 3-4 sesiones (implementar, verificar, cerrar, comprobar);
cada una arranca con el contexto fijo; el implementador acumula decenas de llamadas; los tests completos se
repiten en cada fase; y el diseño trae la barra lateral idéntica en cada pantalla.

**Método.** (1) Mide, en bytes, todo lo que carga una sesión (instrucciones, salida de los hooks,
estado, contrato, especificación). (2) Apunta `/usage` antes y después de una funcionalidad completa.
(3) Aplica las medidas por orden de ahorro y vuelve a medir. (4) No abarates la barrera de calidad
(verificador, tests) sin esa medición.

| # | Medida | Cómo | Ahorro | Riesgo |
|---|---|---|---|---|
| 7.1 | **Especificación por código** | Script que divide los requisitos en `docs/req/<código>.md` + `INDICE.md`; test de que está al día; los agentes leen solo el caso de uso y las reglas que cita su funcionalidad | ~17.000 → ~600 tokens por funcionalidad | Bajo: regenerar tras exportar |
| 7.2 | **Estado pequeño** | El hook inyecta solo «Estado actual» + última sesión; «Decisiones vigentes» y «Descartado» se consultan con Grep; el Historial conserva 1 entrada y el resto va a `docs/historial.md` (script + exigencia en `check_progress.py`) | Al aplicarlo: estado inyectado ~5.700 tokens → salida completa del hook ~2.200; PROGRESS.md 43 → 27 KB. **Tras 24 funcionalidades volvió a ~5.800 tokens** (hook 23 KB; PROGRESS.md 56 KB) porque «Estado actual» acumula (§6). Añade un límite de tamaño en `check_progress.py` | Muy bajo, si se limita el tamaño |
| 7.3 | **Contrato bajo demanda** | Los agentes leen del `feature_list.json` solo su funcionalidad (una línea de `python`/`jq`), no el archivo entero | ~5.000 tokens por sesión que lo lea | Bajo (no aplicado aún; hazlo si el contrato supera ~25 funcionalidades) |
| 7.4 | **Diseño sin repeticiones** | `get_metadata` (árbol corto) y después `get_design_context` solo del frame de contenido; el menú y otros elementos comunes se construyen una vez | ~40-50 % de cada pantalla | Bajo |
| 7.5 | **Tests sin repetir** | Dirigidos mientras se desarrolla; `check` completo y E2E **una vez** al final (y solo E2E si hay interfaz); el verificador los ejecuta una vez; el orquestador, `check` una vez antes del commit y el cierre en modo rápido (`--quick`) | De ~6 ejecuciones completas por funcionalidad a ~3 | Bajo |
| 7.6 | **Artefactos en vez de contexto** | El implementador deja un «informe» en su plan y el cierre lo hace un agente **nuevo** que solo lee el plan; no se reanuda a quien tiene un historial largo | Evita reprocesar ~100.000+ tokens por reanudación | Bajo: el informe debe ser completo |
| 7.7 | **Modelo por tarea** | Cierre documental en el modelo más pequeño (`model: haiku`); verificador en nivel medio; implementación en el principal | Medio-alto | Medio: no abarates el verificador sin medir su calidad |
| 7.8 | **Sesiones y orquestador sobrios** | El orquestador no lee código ni repite informes; conversaciones largas con `/compact` o sesión nueva; lotes pequeños (N bajo) hasta conocer el coste | Medio | Ninguno |
| 7.9 | **Herramientas pesadas, solo con balance** | Antes de integrar una skill o un grafo de conocimiento, mide su coste de carga (p. ej. una skill de ~10.000 tokens) frente a lo que ahorra | Evita un sobrecoste | — |

**Sobre grafos de conocimiento (p. ej. graphify).** Aquí se evaluó y se descartó (motivo en el estado del
proyecto): la skill pesa ~10.000 tokens y se carga al invocarla; el código se indexa sin LLM pero los
documentos sí gastan tokens; en un repo pequeño el mapa «dónde está cada cosa» ya cabe en
`docs/arquitectura.md` (~1.100 tokens) más Grep; hay que mantener el grafo al día tras cada funcionalidad; y
una instrucción global del tipo «si existe el grafo, trata toda pregunta como consulta al grafo»
redirigiría a los agentes en cada duda. Reconsidéralo si el repo supera unos 200 archivos o si las
transcripciones muestran que las sesiones gastan mucho en explorar.

**Qué se aplica en qué fase.** Fase 0: medir lo que cargará cada sesión. Fase 2: 7.1, 7.2, 7.4 y 7.5 forman
parte de la construcción (scripts y hooks), no son un añadido. 3.6 (si se usa): 7.6, 7.7 y 7.8. Fase 3:
comprobar con la lista de la sección 4 y **medir una funcionalidad real** antes de dar por buena la
optimización.

---

## Prompt de arranque

Copia esto en una sesión nueva, en modo plan, en la carpeta del proyecto:

```text
Quiero montar el harness de este proyecto antes de programar nada. Sigue la guía
informes/guia-crear-harness.md (o la que te adjunto) y sus principios.

Fuentes del proyecto:
- Requisitos: <enlace, archivo o herramienta>
- Diseño de interfaz: <enlace o "no hay">
- Normas o apuntes del equipo: <enlace o "no hay">

Proceso:
1. Fase 0: lee las fuentes, haz inventario del entorno real (SO, herramientas instaladas, git) y
   pregúntame solo lo que cambie el plan (stack, alcance del MVP, fuentes de verdad, git y remoto,
   tamaño del equipo), con opciones y una recomendada. Lista las incoherencias que veas en la
   especificación como preguntas.
2. Fase 1: escríbeme un plan con la arquitectura y el harness por subsistema, incluyendo lo que
   descartas y por qué. No construyas hasta que lo apruebe.
3. Fase 2: construye por subsistemas, ejecutando cada pieza al crearla, con commits atómicos.
4. Fase 3: verifica el harness con la lista de la sección 4, provocando cada fallo.
5. Fase 4: revisemos juntos feature_list.json antes de fijarlo, sobre todo el orden por dependencias.
6. En todas las fases aplica la sección 7 (ahorro de contexto): se diseña desde el principio y se mide
   con una funcionalidad real, no se añade cuando el gasto ya se ha disparado.

Reglas: no inventes requisitos; no hagas push; no apliques tú los cambios del contrato ni los de tus
propios permisos; explícame cada pieza (qué es, para qué y por qué aquí) cuando te lo pida.
```
