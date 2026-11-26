---
description: Modo autónomo: abre e implementa la siguiente funcionalidad sin pedir OK; todo lo que propones se da por válido (lo lanza scripts/autonomo.py)
allowed-tools: Read, Grep, Glob, Edit, Write, Skill, Agent, Bash(uv run *), Bash(make *), Bash(bash scripts/*), Bash(git status*), Bash(git diff*), Bash(git log*), Bash(git show*)
---
**MODO AUTÓNOMO.** El usuario ha delegado la funcionalidad completa: lo que tú propongas es lo que se
hace. Este comando **sustituye los pasos 4, 5 y 6 de `/siguiente`** (dudas, plan y espera del OK) y
el paso 4 de `/handoff` (el commit). No uses AskUserQuestion, no esperes confirmaciones y no termines
con preguntas. Nadie va a contestar: decide, registra la decisión y sigue.

La funcionalidad es la que indica la primera línea del mensaje (`FUNCIONALIDAD: <id>`). Debe coincidir
con la primera de `feature_list.json` con `"passes": false`; si no coincide, para y dilo.

## 1. Precondiciones
`git status` limpio y `uv run python scripts/tasks.py check` en verde. Lee "Estado actual" de
PROGRESS.md. Si hay **Bloqueos**, o una funcionalidad **En curso** distinta de esta, no toques nada
más: termina explicando el motivo (el script lo detecta y se detiene).

## 2. Contexto justo
Como en `/siguiente`: solo lo que cita la funcionalidad (CU/REGN/RQF en `docs/requisitos.md`, ADR
afectados, su pantalla en `docs/analisis.md` y su nodo de Figma de `docs/ui.md` con la skill
`figma-design-to-code`). Tu mensaje de sesión y los de las funcionalidades ya cerradas (Historial y
"Decisiones vigentes" de PROGRESS.md) fijan el patrón: reutilízalo, no lo reinventes.

## 3. Dudas: decide tú, con estas reglas (en este orden)
1. Los pasos de la funcionalidad (`feature_list.json`) son el contrato: cúmplelos tal cual.
2. `docs/requisitos.md` y los ADR prevalecen sobre el Figma y sobre `docs/analisis.md`. Si el Figma
   contradice un requisito o un ADR, sigue el requisito y deja la pregunta en "Preguntas para el equipo".
3. Entre varias lecturas válidas, elige la **más pequeña y conservadora** que cumpla los pasos. No
   inventes campos, reglas ni pantallas que ningún documento pida.
4. Lo que no esté en los pasos y dependa de otra funcionalidad (pedidos, QR, correo, datos de
   demostración…) queda fuera: déjalo anotado, no lo adelantes.
5. Cada decisión que habrías preguntado se registra (apartado 4) con las alternativas y el motivo.

**Nunca**, aunque parezca la salida fácil: añadir dependencias (`uv add`), editar `feature_list.json`
salvo `passes`, escribir en PROTEUS o Figma, deshacer un ADR, `git push`, `git add`, `git commit`,
`--no-verify`, poner `passes: true` sin el visto bueno del subagente `verificador`, ni saltarte la
restricción 3, 4 o 6 de CLAUDE.md. Si no puedes cumplir los pasos sin hacer una de esas cosas, o hay
una contradicción que no se resuelve con las reglas de arriba, **no la fuerces**: escribe el motivo en
"Bloqueos" de PROGRESS.md (con la funcionalidad y qué haría falta), deja el árbol como esté y termina.

## 4. Plan: lo escribes y queda aprobado
Crea `docs/plans/auto/AAAA-MM-DD-<id>.md` (fecha del sistema) con:
- `- **Estado:** en ejecución` (la línea que lista el hook de inicio), la funcionalidad y sus pasos.
- **Decisiones tomadas sin confirmación**: una por cada duda, con la elección, las alternativas y el
  motivo. Es lo que el usuario revisará después; sé concreto.
- **Plan de tests**: tabla paso → test (con el id y el código de PROTEUS) → **qué comprobará** →
  archivo de test → archivos de `app/` que tocará (y el E2E si toca la interfaz).
- Si cumple los criterios de `docs/plans/README.md`, añade ahí mismo el diseño (modelo, dominio, flujo).
No esperes aprobación: empieza a implementar.

## 5. Implementar
Marca la funcionalidad **En curso** en PROGRESS.md. Tests primero (en rojo: confírmalo ejecutándolos),
luego el código (verde). Sigue el patrón del repo: reglas en `app/domain/`, acceso a datos en
`app/db/`, routers solo orquestan, hora desde el `Reloj`, estilos desde `tokens.css`. Ejecuta `check`
y, si toca la interfaz, `e2e`, y compara las capturas con el nodo de Figma.

Lanza el subagente `verificador` con el id y el contexto. Si rechaza, corrige y vuélvelo a lanzar
(hasta 3 intentos); si sigue rechazando, es un bloqueo. `passes: true` solo con su visto bueno.

## 6. Cierre (como `/handoff`, pero sin commit)
1. `check` en verde (y `e2e`).
2. `passes: true` solo para lo aprobado por el verificador.
3. Reescribe PROGRESS.md como pide `/handoff`: "Estado actual" (con un "Siguiente paso" que nombre
   archivos concretos), "Decisiones vigentes", "Descartado", y una entrada de "Historial" que empiece por
   `[modo autónomo]`, diga qué se hizo y qué se descubrió, y remita a `docs/plans/auto/<archivo>.md`.
   Las dudas que afecten a otra funcionalidad o al equipo van a "Preguntas para el equipo" (con la
   funcionalidad afectada).
4. En el plan de `docs/plans/auto/`, cambia el estado a `- **Estado:** cerrado`.
5. **No ejecutes `git add` ni `git commit`**: el script lo hace tras verificarlo todo. Escribe el
   mensaje de commit en `var/autonomo/commit-msg.txt`: primera línea con el id de la funcionalidad y
   los códigos de PROTEUS (CU/REGN/RQF), un cuerpo breve con lo hecho y las decisiones sin confirmar
   más relevantes. Sin línea `Co-Authored-By` (la añade el script).
6. Termina con dos o tres líneas: qué se cerró y, si hubo bloqueo, cuál.
