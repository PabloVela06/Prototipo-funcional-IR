# ADR-005 · Inconsistencias de la documentación y su resolución

- **Estado:** aceptada (2026-11-26). Resuelta por el usuario.
- **Aplicado en PROTEUS** el 2026-11-26 (todos los cambios de la última columna) y `docs/` regenerado.
  Casos de uso nuevos: **CU-018 Modificar un proveedor** y **CU-019 Registrar una marca**.
  Mapeo de citas antiguas: RF-nn→RQF-0nn, OBJ-0n→OBJN-00n, RN según la numeración del análisis
  (dentro de los REGN, RN-nn→REGN-0nn), RNF-02→RQNF-001, RNF-05→RQNF-006, RNF-06→RQNF-004,
  RNF-07→RQNF-008, RI-01→RINT-001, RI-02→RINT-002, RI-05→RINT-004.

| # | Inconsistencia | Resolución | Cambio en PROTEUS |
|---|---|---|---|
| 1 | Plazos de aviso: "un mes, 15 días y al límite" (RQNF-001, REST-007) frente a "30, 15 y 3 días" (RQF-012, RINT-001, pantalla 10) | **30, 15, 3 y 0 días** (0 = ya caducado, CU-006) antes de la fecha límite de uso. El de 3 días tiene prioridad alta. | Unificar RQNF-001, REST-007, RQF-012 y RINT-001 a 30/15/3/0. |
| 2 | REST-008 pide una restricción especial genérica y distinguir termolábiles; el modelo de clases solo tiene `temperaturaMaxima` | **Solo temperatura máxima**, opcional (RQF-021). No hay restricción genérica. | Reescribir REST-008 (y RQNF-002 si menciona cadena de frío). |
| 3 | "Editar proveedor" y "Nueva marca" no tienen caso de uso | Se incluyen en el MVP. | Añadir dos casos de uso nuevos. |
| 4 | REST-009 habla de un "proveedor preferente" por producto | La preferencia es de **marca**, no de proveedor (coincide con CU-008). El proveedor de cada línea se elige por precio con los datos del catálogo (ADR-006). | Reescribir REST-009: marca preferente. |
| 5 | Numeración de reglas: los textos citan RN-xx/RF-xx y PROTEUS usa REGN-0xx/RQF-0xx | Se usan siempre los códigos de PROTEUS. | Sustituir las citas RN-xx/RF-xx de los textos por los códigos actuales. |
| 6 | El modelo no tiene `Proveedor.pedidoMinimo` y RQF-014 y la pantalla 08 lo piden | El pedido mínimo (igual que precios, disponibilidad y gastos de envío) **no se registra**: se obtiene de la web del proveedor (ADR-006). El modelo de clases era correcto. | Quitar el pedido mínimo del registro de proveedores: RQF-014, CU-012 (pasos 2-3), pantalla 08 y diálogos Nuevo/Editar proveedor. |
| 7 | Si un envase salta varios umbrales a la vez (equipo apagado), CU-005 no dice cuántos avisos | **Solo el umbral más próximo**; los anteriores se dan por avisados. | Precisar el paso 3 de CU-005. |

La tabla interna `Alerta` (para no repetir avisos, CU-005/006/007) se mantiene: es estado del sistema,
no un dato de proveedor.
