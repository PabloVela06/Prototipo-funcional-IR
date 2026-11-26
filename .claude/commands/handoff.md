---
description: Cierra la sesión: verifica, actualiza PROGRESS.md y feature_list.json, y hace commit
allowed-tools: Bash(make check), Bash(uv run python scripts/tasks.py check), Bash(git status*), Bash(git diff*), Bash(git add*), Bash(git commit*), Bash(bash scripts/check-handoff.sh), Bash(uv run python scripts/archivar_historial.py)
---
Cierra la sesión:
1. Ejecuta `make check` (sin make: `uv run python scripts/tasks.py check`). Si falla, arréglalo o
   documenta exactamente qué falla y por qué.
2. Actualiza `passes` en feature_list.json solo para lo verificado (Definition of Done de CLAUDE.md,
   incluido el visto bueno del subagente `verificador`).
3. En PROGRESS.md:
   - Reescribe "Estado actual" entero, sin inventariar archivos. El "Siguiente paso" debe nombrar
     archivos concretos y bastar a alguien sin contexto. Mantén separados "Bloqueos" (impiden seguir
     ahora), "Pendiente de aplicar" (decidido, falta hacerlo) y "Preguntas para el equipo" (cada una
     con la funcionalidad a la que afecta).
   - Añade a "Descartado" lo que probaste y no funcionó, con el motivo.
   - Añade a "Decisiones vigentes" lo que se decidió, con el motivo.
   - Añade una entrada al principio de "Historial": hecho y descubierto. Después ejecuta
     `uv run python scripts/archivar_historial.py`: deja solo esa entrada y mueve las anteriores a
     `docs/historial.md` (si no, `make check` falla).
   - Escribe hechos verificables. Si algo no pasa sus tests, dilo así.
4. Haz commit del código junto con PROGRESS.md y feature_list.json. El mensaje cita los ids de
   funcionalidad y los códigos de PROTEUS (CU/REGN/RQF) afectados.
5. Ejecuta `bash scripts/check-handoff.sh`. Si lista algo pendiente, corrígelo y repítelo hasta que
   diga "Cierre completo".
6. Termina con un resumen de dos o tres líneas: qué se cerró y cuál es el siguiente paso. Recuerda al
   usuario que el `git push` lo hace él.
