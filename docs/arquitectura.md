# Arquitectura del MVP

Implementa la "Arquitectura lógica del sistema" del Documento de Análisis (`docs/analisis.md`).
Las decisiones y sus motivos están en `docs/decisiones/`.

## Capas y dónde va cada cosa

| Capa (análisis) | Carpeta | Regla |
|---|---|---|
| Presentación | `app/web/routers/`, `templates/`, `static/` | Solo recoge la petición, llama al dominio y pinta. **Ninguna regla de negocio aquí.** Pantallas = páginas Jinja2; diálogos = *partials* cargados con HTMX. |
| Lógica de negocio | `app/domain/{productos,stock,proveedores,pedidos,alertas}.py` | Un módulo por subsistema (SUBS-001…005). Las reglas (REGN-xxx) son funciones puras siempre que se pueda: reciben datos y `hoy`, devuelven resultado. |
| Persistencia | `app/db/` (`base.py`, `models.py`, `seed.py`) | SQLAlchemy 2.x sobre SQLite. Modelos = clases del modelo conceptual. |
| Integraciones externas | `app/integrations/email.py`, `app/integrations/catalogo.py` | Correo de alertas (RINT-001): backend `file` (desarrollo/tests: `.eml` en `var/outbox/`) o `smtp`. Catálogo de proveedores (RINT-004, ADR-006): interfaz `CatalogoProveedores`; en el MVP, `CatalogoPrueba` con datos fijos. |
| Actor Tiempo (ACT-002) | `app/jobs/revision_diaria.py` | APScheduler dentro del proceso a `ALERTAS_HORA`; ejecutable a mano con `uv run python -m app.jobs.revision_diaria --fecha AAAA-MM-DD`. |

`app/clock.py`: **todo** lo que dependa del día pide la fecha a un `Reloj` (ADR-003).

## Modelo de datos (modelo de clases del análisis)

Usuario · Proveedor · Pedido · LineaPedido · Producto · GrupoFuncional · Marca · Lote · Envase,
enums `EstadoEnvase {en_stock, fuera_de_stock}` y `MotivoRetirada {caducado, agotado, deterioro}`.

Operaciones derivadas → funciones de dominio:
- `fecha_limite_uso(envase)` — REGN-001: la más próxima entre caducidad del lote y apertura + validez.
- `existencias(producto)` — REGN-010: envases en stock × unidades por envase, nunca negativas.
- `importe(pedido)`, `importe_total(pedido)` (= importe + gastos de envío), `subtotal(linea)`.

El proveedor solo guarda datos de contacto (nombre, correo, teléfono, URL). Precio, disponibilidad,
pedido mínimo y gastos de envío vienen del catálogo (ADR-006).

Recepción en varios envíos (ADR-007): `Lote.fecha_recepcion`; `LineaPedido.envases_recibidos()` se calcula
con sus lotes; el pedido sigue pendiente hasta completarse o cerrarse como incompleto.

Añadido respecto al modelo de clases (ADR-005):
- `Alerta` (tipo, umbral, envase o grupo, fecha de envío): para no repetir avisos ya enviados
  (excepción "Sin umbrales nuevos" de CU-005/CU-007) y mostrar la hora del último envío (pantalla 01).

## Estados (diagramas de estado del análisis)

- **Envase:** en stock (vigente → aviso 30 d → aviso 15 d → aviso 3 d → caducado, 0 d) → retirado. Se
  permiten saltos entre estados de vigencia; si se saltan varios umbrales, solo se avisa del más próximo
  (ADR-005). Un caducado sigue en existencias hasta que se retira.
- **Pedido:** la sugerencia no se guarda; al aceptarla nace PendienteDeRecibir (fecha de realización) →
  RecibidoParcialmente → Recibido | CerradoIncompleto (ambos con fecha de entrega) | Cancelado (ADR-007).
- **Producto / grupo:** SinStock (0 unidades) | StockBajo (suma del grupo por debajo del mínimo, REGN-014) | ConStock.

## Compra sugerida (CU-009, con catálogo de prueba, ADR-006)

1. Entran los grupos con stock bajo y los productos con envases dentro de umbral de caducidad (REGN-012).
2. Se consulta el catálogo de cada proveedor registrado: precio y disponibilidad por producto, pedido
   mínimo y gastos de envío. Un proveedor caído o un producto no disponible se tratan como en CU-009.
3. Por grupo: el producto preferido (marca preferida, REGN-006) si está disponible; si no, el más económico
   disponible. Sin precio en ningún proveedor = no disponible para la compra (REGN-018).
4. Cantidad: los envases necesarios para superar el stock mínimo del grupo.
5. Reparto entre proveedores buscando el menor precio total y el menor número de proveedores, e
   intentando alcanzar el pedido mínimo de cada uno; si no se alcanza, se suman sus gastos de envío (REGN-007).
6. Nada se guarda hasta "Aceptar compra" (REGN-008); los pedidos aceptados comparten fecha de realización (REGN-017).

El detalle se acordará en `docs/plans/` antes de implementarlo.
