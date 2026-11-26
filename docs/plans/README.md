# Planes de trabajo

Un plan es un documento de diseño acordado **antes** de programar un trabajo que ocupa varias sesiones.
Escribe uno (con el modo plan del agente) si se cumple alguna condición:

- El trabajo va a ocupar más de una sesión.
- Toca varios módulos o cambia interfaces entre ellos.
- Hay varios enfoques válidos y elegir mal es caro de deshacer.
- Tiene riesgo (datos, pagos, autenticación).

Nombre: `AAAA-MM-DD-tema.md`. Mientras se ejecuta, incluye la línea `- **Estado:** en ejecución`; el
hook de inicio de sesión lista los planes con esa línea. Primer candidato: la compra sugerida
(`compra-01` a `compra-03`).
