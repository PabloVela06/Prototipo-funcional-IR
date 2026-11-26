# ADR-004 · Alcance del MVP

- **Estado:** aceptada (2026-11-25)

## Decisión
**Dentro:**
- Catálogo: CU-010, CU-015, CU-011, CU-008 y CU-019.
- Proveedores: CU-012 y CU-018.
- Entradas: CU-001 sin QR.
- Inventario y ficha: CU-002.
- Envases: CU-003 y CU-004.
- Caducidades: REGN-003 y RQF-009.
- Alertas: CU-005, CU-006 y CU-007, en el panel y por correo.
- Compra sugerida (CU-009, CU-014), con los datos de proveedores de un catálogo de prueba (ADR-006),
  e historial de pedidos (CU-013).
- Perfil.

**Fuera, con su justificación:**

| Qué | Por qué |
|---|---|
| QR (RQF-002, RINT-002) | REGN-009: "el QR es una vía opcional de registro". El botón aparece deshabilitado. |
| Agente de IA que lee las webs de proveedores (RINT-004) | Es para la versión definitiva. En el MVP, RINT-004 se cubre con una interfaz de catálogo y datos de prueba (ADR-006, que corrige la versión anterior de esta fila: REST-003 es un error). |
| Exportación a PDF u hoja de cálculo (RINT-003) | La pantalla 05 se imprime con `@media print`, lo que cubre la inspección (REGN-003). |
| Inicio de sesión y contraseña del usuario (RQI-001) | Un único usuario en su propio equipo (REST-001). Se mantiene en PROTEUS para el producto final. |
| Editar y eliminar producto (CU-016, CU-017) | La propia documentación marca CU-017 como pendiente. Se deja como ampliación. |

## Algoritmo de compra sugerida
Ver `docs/arquitectura.md`. Su detalle se acordará en `docs/plans/` antes de implementarlo.
