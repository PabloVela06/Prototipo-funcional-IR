# ADR-002 · SQLite + SQLAlchemy, sin migraciones en el MVP

- **Estado:** aceptada (2026-11-25)

## Contexto
Un único usuario (REST-001), un único equipo y sin servidor. RQNF-002 pide integridad y que no se
pierdan datos.

## Decisión
- SQLite en `var/madeja.db` y SQLAlchemy 2.x, con claves foráneas activadas (`PRAGMA foreign_keys=ON`).
- Las invariantes (existencias ≥ 0, producto del lote = producto de la línea) se comprueban en el
  dominio y, donde se pueda, con CHECK en la base de datos.
- **Sin Alembic en el MVP:** el esquema se crea con `create_all`, y `make seed` recrea la base de
  datos con datos de demostración.
- **Datos de demostración en cada arranque** (añadido el 2026-11-28, a petición del usuario): con
  `DATOS_DEMO_AL_ARRANCAR=1` (valor por defecto), la app borra y vuelve a llenar la base con
  `app/db/seed.py` cada vez que arranca, para poder simular siempre la compra sugerida (CU-009).
  Con `0`, la base se conserva entre arranques. Los tests y los E2E lo desactivan.

## Consecuencias
- Cambiar un modelo exige `make seed` (se pierden los datos locales). Es aceptable mientras no haya
  datos reales del cliente.
- Con `DATOS_DEMO_AL_ARRANCAR=1` se pierde en cada arranque lo registrado en la sesión anterior
  (también con la recarga automática de `make run`, cada vez que cambia el código), lo que es incompatible con
  RQNF-002 en un uso real: antes de usarlo con datos del cliente, poner `DATOS_DEMO_AL_ARRANCAR=0`.
- Antes de usarlo con datos reales hay que introducir migraciones (Alembic). Queda anotado como
  trabajo futuro.
- La arquitectura permite pasar a PostgreSQL si crece a 1–5 usuarios (REST-001): basta con cambiar
  `DATABASE_URL`.
