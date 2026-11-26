---
description: Modo autónomo: implementa las N siguientes funcionalidades sin pedir OK; todo lo que propongan los subagentes se da por válido
allowed-tools: Read, Grep, Glob, Edit, Write, Agent, SendMessage, ToolSearch, Skill, Bash(uv run *), Bash(make *), Bash(bash scripts/*), Bash(git status*), Bash(git diff*), Bash(git log*), Bash(git show*), Bash(git branch*), Bash(git switch -c autonomo/*), Bash(git add*), Bash(git commit*), Bash(ls*), Bash(mkdir -p *), Bash(curl -sS -f -L -o static/*), mcp__claude_ai_Figma
---
Implementa las **$ARGUMENTS** siguientes funcionalidades de `feature_list.json` (pareja de `/siguiente`
y `/handoff`) **sin ninguna intervención del usuario**. Lo que propongan los subagentes se da por
válido: no se pregunta ni se espera un OK en ningún paso.

Tú eres el **orquestador**: coordinas, compruebas y haces los commits. El trabajo pesado lo hace, por
cada funcionalidad, un subagente `implementador` con contexto limpio (así tu contexto no crece con
cada una). Sigue `CLAUDE.md` en todo lo que este comando no cambia.

## 0. Argumento
`N` = `$ARGUMENTS` debe ser un entero ≥ 1. Si falta o no lo es, no hagas nada y explica el uso
(`/autonomo 2`). Es lo único por lo que puedes parar a preguntar.

## 1. Preparación
1. `git status` limpio y `uv run python scripts/tasks.py check` en verde. Si no, para y explica.
2. Lee «Estado actual» de PROGRESS.md. Si hay **Bloqueos** o una funcionalidad **En curso**, para.
3. Cola: las N primeras de `feature_list.json` con `"passes": false`, en su orden. Si quedan menos de
   N, haz las que queden y avisa. Anota cuántas hay cerradas (`uv run python -c` con `json`).
4. Rama de trabajo: `git switch -c autonomo/AAAA-MM-DD-HHMM`, con la fecha y hora del sistema
   (`uv run python -c "import datetime; print(datetime.datetime.now().strftime('%Y-%m-%d-%H%M'))"`).
   Así lo hecho se revisa o se descarta entero antes de fusionar. Muestra la cola y la rama en una línea.

## 2. Para cada funcionalidad de la cola (una a la vez: WIP = 1)

**a. Implementar.** Lanza un subagente (`subagent_type: implementador`; si ese tipo no existe en esta
sesión, usa `general-purpose` y dile que lea y siga `.claude/agents/implementador.md`) con este
mensaje: `MODO AUTÓNOMO · FUNCIONALIDAD: <id> · FASE A`. No le pases más contexto: lo reúne él. Guarda
su identificador para reanudarlo.
- Si su informe empieza por `BLOQUEO:` → ve al paso 3 (detener).

**b. Verificar.** Lanza el subagente `verificador` con el id de la funcionalidad y el resumen del
informe (decisiones, capturas, diferencias con el Figma). Debes lanzarlo tú: el implementador no puede.
- Si rechaza, reanuda al implementador (`SendMessage` a su identificador; si no está disponible, lanza
  otro `implementador` con el informe del verificador y el estado del repo) con
  `CORRECCIÓN` y el informe, y vuelve a lanzar al verificador. Hasta **3 rondas**; si sigue rechazando,
  paso 3 (detener).

**c. Cerrar.** Reanuda al implementador con `FASE B` (el verificador aprobó). Te devuelve `CERRADA`.

**d. Comprobar por tu cuenta** (no te fíes del informe):
1. `git diff -U0 feature_list.json` cambia **solo** `"passes": false` → `true` de esta funcionalidad
   (y `scripts/check_feature_list.py` pasa con `check`).
2. `uv run python scripts/tasks.py check` en verde.
3. PROGRESS.md no declara bloqueos y `var/autonomo/commit-msg.txt` existe y no está vacío.
Si algo falla, devuélveselo al implementador (una sola vez); si persiste, paso 3.

**e. Commit.** Crea `var/autonomo/commit-final.txt` con el mensaje del implementador, una línea en
blanco y la línea `Co-Authored-By` que indique tu configuración de atribución. Ejecuta `git add -A` y
`git commit -F var/autonomo/commit-final.txt`. **Nunca** `--no-verify`, `-n` ni `git push`. Si falla el
hook `pre-commit`, devuelve el error al implementador (una vez) y repite.

**f. Cierre.** `bash scripts/check-handoff.sh` debe decir «Cierre completo»; si no, arréglalo con el
implementador (una vez). Escribe una línea de progreso: `✔ <id> · <n> tests · commit <hash>`.

## 3. Detenerse
Para en cuanto una funcionalidad no se pueda cerrar: bloqueo declarado, verificador que rechaza 3
veces, o fallo que persiste tras reintentarlo. No sigas con la siguiente (dependen unas de otras), no
deshagas nada (deja el árbol como esté para que se inspeccione) y no empieces otra rama.

## 4. Resumen final
Una tabla breve: funcionalidad · resultado · commit. Si te detuviste, di en qué funcionalidad y por qué.
Después, qué debe revisar el usuario: las decisiones sin confirmar en `docs/plans/auto/`, «Preguntas
para el equipo» y «Decisiones vigentes» de PROGRESS.md, y `git log` y `git diff main...HEAD` de la rama.
Recuérdale que el `git push` y la fusión los hace él.

## Lo que este modo no cambia
Definition of Done, subagente `verificador` (obligatorio antes de `passes: true`), contrato (solo
`passes`), cero dependencias nuevas, ningún `git push` ni `--no-verify`, y no escribir en PROTEUS ni
Figma. Los subagentes solo hacen commit a través de ti.
