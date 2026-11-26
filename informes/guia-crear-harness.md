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
| `docs/requisitos.md` | Copia de los requisitos con sus códigos originales | Si salen de una herramienta externa, genera el archivo con un script exportador y pon «no editar a mano» en la cabecera. |
| `docs/arquitectura.md` | Capas, carpetas, modelo de datos, algoritmos clave | Lo que el agente necesita para saber dónde va cada cosa. |
| `docs/ui.md` | Pantalla → nodo o archivo de diseño → ruta → casos de uso; tokens de diseño | Solo si hay interfaz. Evita que el agente lea el diseño entero. |
| `docs/decisiones/ADR-NNN-*.md` | Contexto, decisión, alternativas descartadas, consecuencias | Uno por decisión. Incluye las respuestas del usuario a las incoherencias. |
| `docs/plans/README.md` | Cuándo escribir un plan y cómo marcarlo «en ejecución» | Git no guarda carpetas vacías: sin este archivo la carpeta no existe al clonar. |
| `docs/propuestas/` | Propuestas de cambio del contrato en formato antes → después | Ver 3.4. |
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
  las dos listas de tareas idénticas; un test o el `check` puede comparar ambas.
- **Permisos** (`.claude/settings.json`):
  - `allow`: comandos oficiales del proyecto, lecturas de git, lecturas de herramientas externas.
  - `ask`: `git commit`, añadir dependencias, escrituras en herramientas externas.
  - `deny`: `git push`, `git commit --no-verify` y `-n`, `git reset --hard`, `rm -rf`, leer `.env`,
    borrados en herramientas externas y el modo de saltarse el validador del contrato.
- **MCP**: solo los que el proyecto necesite. El servidor de un proyecto va en `.mcp.json`; los
  conectores personales, no.
- **Subagente verificador** (`.claude/agents/verificador.md`): sin Edit ni Write; recibe el id de una
  funcionalidad y dictamina si cumple la Definition of Done, paso por paso, con un formato fijo.
- **Comandos propios**: `/siguiente` para abrir una funcionalidad y `/handoff` para cerrarla (3.4).

### 3.3 Entorno

- **Versiones fijadas**: archivo de versión del runtime y lockfile. Instalar siempre en modo congelado
  (`uv sync --frozen`, `npm ci`). Con más de un runtime, un gestor tipo `mise`.
- **`scripts/setup.sh`** idempotente: dependencias, navegadores de los E2E, `.env` desde
  `.env.example` (sin pisar el existente), base de datos con datos de demostración, activación del hook
  de git. Ejecutarlo dos veces no debe romper nada.
- **`scripts/check-env.sh`** (`make doctor`), rápido, con `OK` / `AVISO` / `ERROR` y el arreglo de cada
  fallo. Comprueba: runtime y versión, lockfile sincronizado, `.env`, base de datos, navegador de los E2E,
  hook de git activo y **deriva de las fuentes externas** (rama de la herramienta de requisitos por detrás
  de la principal, cambios sin subir, copia en `docs/` más antigua que la fuente). Solo los fallos que
  impiden trabajar son ERROR.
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
  hechos y no narrativa, concreto, honesto con lo que no pasa, sin repetir el diff.
- **`scripts/check_progress.py`** en `make check`: títulos presentes y en orden, campos del estado,
  comentario cerrado. Los hooks recortan el archivo por sus títulos: si uno desaparece, las sesiones
  nuevas dejan de recibir el estado sin que nada falle.
- **Hooks de sesión** (`.claude/hooks/`, registrados en `settings.json`):
  - SessionStart (`startup|clear|compact`): estado del entorno (`doctor`), estado actual y última
    sesión de `PROGRESS.md`, planes en ejecución, estado del contrato y últimos commits. Siempre
    `exit 0`, porque si no la salida no llega al agente.
  - SessionEnd: ejecuta el comprobador de cierre en modo rápido y, si falla, deja un aviso que el hook
    de inicio mostrará en la siguiente sesión.
- **`/handoff`** (`.claude/commands/handoff.md`) y **`scripts/check-handoff.sh`**: cierre de sesión con
  `make check`, actualización de `passes` solo para lo verificado, reescritura de `PROGRESS.md`, commit
  conjunto y comprobación final (nada sin commit, `PROGRESS.md` actualizado si hubo commits, sin código
  de depuración en el diff) hasta «Cierre completo».
- **`/siguiente`** (`.claude/commands/siguiente.md`): apertura de una funcionalidad. Comprueba
  precondiciones, retoma la que esté en curso, lee solo el contexto que la funcionalidad cita, pregunta
  dudas, propone una tabla paso → test → archivo y espera el OK antes de programar. Un hook de inicio no
  puede hacer esto: solo inyecta texto y no puede preguntar ni esperar.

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
  proyecto.**
- **CI** con remoto: dependencias congeladas y `make check` en cada push y pull request.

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

Reglas: no inventes requisitos; no hagas push; no apliques tú los cambios del contrato ni los de tus
propios permisos; explícame cada pieza (qué es, para qué y por qué aquí) cuando te lo pida.
```
