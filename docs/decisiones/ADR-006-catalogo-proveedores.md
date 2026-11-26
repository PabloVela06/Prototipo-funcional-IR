# ADR-006 · Datos de proveedores desde un catálogo (de prueba en el MVP)

- **Estado:** aceptada (2026-11-26). Sustituye la parte de ADR-004 que aplicaba REST-003.

## Contexto
CU-009 y RINT-004 dicen que los precios se leen de la web de cada proveedor. REST-003 decía que se
introducían a mano. El usuario confirma que **REST-003 es un error**: ningún dato del proveedor que
cambie con el tiempo se introduce a mano (precio y disponibilidad por producto, pedido mínimo y
gastos de envío). En la versión definitiva, un **agente de IA** leerá esos datos de las webs.

## Decisión
- `app/integrations/catalogo.py` define la interfaz `CatalogoProveedores`:
  - `consultar(proveedor, productos)` → por producto, precio por envase o "no disponible", y del
    proveedor, pedido mínimo y gastos de envío. Puede fallar ("página no disponible").
- **MVP:** `CatalogoPrueba`, que lee datos de prueba versionados (p. ej. `app/integrations/catalogo_prueba.json`),
  con casos para todas las excepciones de CU-009: proveedor caído, producto no disponible, producto sin
  precio en ningún proveedor y pedido mínimo no alcanzado.
- **Versión definitiva:** otra implementación de la misma interfaz (agente de IA). No cambia el dominio.
- En el registro de proveedores solo se guardan los datos de contacto: nombre, correo, teléfono y URL.
  La URL es la que usará el agente.
- El precio queda congelado en la línea del pedido al aceptar la compra (REGN-015).
- Un producto sin precio en ningún proveedor es **no disponible para la compra** (REGN-018, creada el
  26/11/2026): nunca se pide su precio a mano. Si era el preferido, se propone el disponible más
  económico del grupo; si no hay ninguno, el grupo aparece en «No disponibles para la compra».
- En la compra sugerida solo se edita el número de envases (pantalla 06).

## Consecuencias
- RINT-004 entra en el MVP como interfaz con datos de prueba. El agente de IA queda fuera.
- La compra sugerida es determinista en los tests porque el catálogo de prueba es fijo.
- La pantalla 08 solo muestra los datos de contacto del proveedor; el pedido mínimo y los gastos de
  envío leídos del catálogo se ven en la compra sugerida (pantalla 06), sin poder editarse.
