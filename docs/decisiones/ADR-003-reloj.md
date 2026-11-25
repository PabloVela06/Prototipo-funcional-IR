# ADR-003 · Reloj inyectable para todo lo que depende de "hoy"

- **Estado:** aceptada (2026-11-25)

## Contexto
Las funciones centrales dependen de la fecha: la fecha límite de uso (REGN-001), los avisos a 30, 15
y 3 días (RQF-012), los caducados (RQF-006) y el stock bajo (RQF-013). RQNF-001 exige que sean
"infalibles". Un test que use la fecha real pasa hoy y falla mañana.

## Decisión
- `app/clock.py` define el protocolo `Reloj` con `hoy()`, y dos implementaciones: `RelojSistema` y
  `RelojFijo`.
- La app lo recibe en `crear_app(reloj=...)` y lo guarda en `app.state.reloj`.
- `FECHA_FIJA=AAAA-MM-DD` en `.env` fija el día para demos y E2E.
- **Prohibido** usar `date.today()` o `datetime.now()` fuera de `app/clock.py`.

## Consecuencias
- Los tests de alertas son deterministas.
- Las demos pueden "viajar" a una fecha concreta para enseñar cada aviso.
