---
description: Modo autónomo: implementa las N siguientes funcionalidades sin pedir OK; todo lo que propongan los subagentes se da por válido
allowed-tools: Read, Grep, Glob, Edit, Write, Agent, SendMessage, ToolSearch, Skill, Bash(uv run *), Bash(make *), Bash(bash scripts/*), Bash(git status*), Bash(git diff*), Bash(git log*), Bash(git show*), Bash(git branch*), Bash(git switch -c autonomo/*), Bash(git add*), Bash(git commit*), Bash(ls*), Bash(mkdir -p *), Bash(curl -sS -f -L -o static/*), Bash(git remote -v), Bash(git push -u origin autonomo/*), mcp__claude_ai_Figma
---
Implementa las siguientes funcionalidades de `feature_list.json` que indiquen los argumentos
(`$ARGUMENTS`; pareja de `/siguiente` y `/handoff`) **sin ninguna intervención del usuario**. Lo que propongan los subagentes se da por
válido: no se pregunta ni se espera un OK en ningún paso.

Tú eres el **orquestador**: coordinas, compruebas y haces los commits. El trabajo pesado lo hace, por
cada funcionalidad, un subagente `implementador` con contexto limpio, y un `cerrador` barato (modelo
pequeño) para la documentación: así tu contexto no crece con cada una. **Gasta poco tú también:** no
leas código ni documentos que no necesites, no repitas los informes y no ejecutes tests que ya ejecutó
el verificador, salvo `check` una vez antes de cada commit. Sigue `CLAUDE.md` en todo lo que este
comando no cambia.

## 0. Argumentos
- `N`, el primer argumento, debe ser un entero ≥ 1: cuántas funcionalidades implementar.
- `push`, el segundo (opcional), es la **autorización expresa del usuario para subir los commits** al terminar (apartado 5). Sin él, no subes nada. Cualquier otra palabra no es válida.

Si `N` falta o no es válido, o hay un segundo argumento que no es `push`, no hagas nada y explica el uso (`/autonomo 2` o `/autonomo 2 push`). Es lo único por lo que puedes parar a preguntar.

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
su identificador (solo para una `CORRECCIÓN`) y la ruta del plan que te devuelve.
- Si su informe empieza por `BLOQUEO:` → ve al paso 3 (detener).

**b. Verificar.** Lanza el subagente `verificador` con el id de la funcionalidad y la ruta del
plan (su «Informe de la fase A» tiene las decisiones y las capturas). Debes lanzarlo tú: el implementador
no puede.
- Si rechaza, reanuda al implementador (`SendMessage` a su identificador; si no está disponible, lanza
  otro `implementador` con el informe del verificador y el estado del repo) con
  `CORRECCIÓN` y el informe, y vuelve a lanzar al verificador. Hasta **3 rondas**; si sigue rechazando,
  paso 3 (detener).

**c. Cerrar.** Lanza un subagente `cerrador` **nuevo** (no reanudes al implementador: reprocesaría todo
su historial, que es lo más caro) con `MODO AUTÓNOMO · FUNCIONALIDAD: <id> · CIERRE · plan: <ruta>`.
Solo lee el plan; marca `passes`, reescribe PROGRESS.md, archiva el Historial y deja el mensaje de
commit. Te devuelve `CERRADA`. (Si el tipo `cerrador` no existe en esta sesión, usa `general-purpose` con
`model: haiku` y dile que siga `.claude/agents/cerrador.md`.)

**d. Comprobar por tu cuenta** (no te fíes del informe):
1. `git diff -U0 feature_list.json` cambia **solo** `"passes": false` → `true` de esta funcionalidad
   (y `scripts/check_feature_list.py` pasa con `check`).
2. `uv run python scripts/tasks.py check` en verde.
3. PROGRESS.md no declara bloqueos y `var/autonomo/commit-msg.txt` existe y no está vacío.
Si algo falla, devuélveselo (una sola vez) al `cerrador` si es documentación o contrato, o al
`implementador` (reanudándolo) si falla `check` por el código; si persiste, paso 3.

**e. Commit.** Crea `var/autonomo/commit-final.txt` con el mensaje que dejó el cerrador, una línea en
blanco y la línea `Co-Authored-By` que indique tu configuración de atribución. Ejecuta `git add -A` y
`git commit -F var/autonomo/commit-final.txt`. **Nunca** `--no-verify`, `-n` ni `git push` (el único push permitido es el del apartado 5). Si falla el
hook `pre-commit`, devuelve el error al cerrador o al implementador, según sea documentación o código (una
vez), y repite.

**f. Cierre.** `bash scripts/check-handoff.sh --quick` debe decir «Cierre completo» (sin `--quick`
volvería a ejecutar todos los tests, que ya pasaron en el paso d); si no, arréglalo (una vez). Escribe una línea de progreso: `✔ <id> · <n> tests · commit <hash>`.

## 3. Detenerse
Para en cuanto una funcionalidad no se pueda cerrar: bloqueo declarado, verificador que rechaza 3
veces, o fallo que persiste tras reintentarlo. No sigas con la siguiente (dependen unas de otras), no
deshagas nada (deja el árbol como esté para que se inspeccione) y no empieces otra rama.

## 4. Resumen final
Una tabla breve: funcionalidad · resultado · commit. Si te detuviste, di en qué funcionalidad y por qué.
Después, qué debe revisar el usuario: las decisiones sin confirmar en `docs/plans/auto/`, «Preguntas
para el equipo» y «Decisiones vigentes» de PROGRESS.md, y `git log` y `git diff main...HEAD` de la rama.
Recuérdale que la fusión con `main` la hace él, y el `git push` también si no usó `push`.

## 5. Subir los commits (solo si el segundo argumento es `push`)
El usuario autoriza **solo** subir la rama de trabajo, **una vez, al final**, tanto si terminaste toda la
cola como si te detuviste en el apartado 3 (cada commit hecho ya pasó `check`; lo que quede sin confirmar
no se sube).
1. Comprueba que existe el remoto `origin` (`git remote -v`) y que la rama actual empieza por `autonomo/`.
2. `git push -u origin <rama>`: la rama `autonomo/...` y nada más.
3. **Nunca** `--force` (ni `-f`, ni `--force-with-lease`), nunca otra rama (`main` incluida), nunca
   `--no-verify`, y no reintentes con otras opciones si falla.
4. Si no hay remoto, la autenticación falla o el remoto rechaza el push, no insistas ni lo rodees: di
   exactamente qué pasó y que la subida queda para el usuario. Si una regla de permisos te impide
   ejecutarlo, es la decisión del usuario: no la esquives.
5. Añade al resumen final la rama subida y la URL del remoto. Recuerda que subir la rama sube también
   cualquier commit anterior de `main` que aún no estuviera en el remoto, y que la fusión con `main` es
   del usuario.

## Lo que este modo no cambia
Definition of Done, subagente `verificador` (obligatorio antes de `passes: true`), contrato (solo
`passes`), cero dependencias nuevas, ningún `--no-verify`, ningún `git push` salvo el del apartado 5 (y solo
con el argumento `push`), y no escribir en PROTEUS ni Figma. Los subagentes solo hacen commit a través de ti.
