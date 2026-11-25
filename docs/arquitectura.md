# Arquitectura del MVP

Implementa la "Arquitectura lógica del sistema" del Documento de Análisis (`docs/analisis.md`).
Las decisiones y sus motivos están en `docs/decisiones/`.

## Capas y dónde va cada cosa

| Capa (análisis) | Carpeta | Regla |
|---|---|---|
| Presentación | `app/web/routers/`, `templates/`, `static/` | Solo recoge la petición, llama al dominio y pinta. **Ninguna regla de negocio aquí.** Pantallas = páginas Jinja2; diálogos = *partials* cargados con HTMX. |
| Lógica de negocio | `app/domain/{productos,stock,proveedores,pedidos,alertas}.py` | Un módulo por subsistema (SUBS-001…005). Las reglas (REGN-xxx) son funciones puras siempre que se pueda: reciben datos y `hoy`, devuelven resultado. |
| Persistencia | `app/db/` (`base.py`, `models.py`, `seed.py`) | SQLAlchemy 2.x sobre SQLite. Modelos = clases del modelo conceptual. |
| Integraciones externas | `app/integrations/email.py` | Correo de alertas (RINT-001). Backend `file` (desarrollo/tests: `.eml` en `var/outbox/`) o `smtp`. |
| Actor Tiempo (ACT-002) | `app/jobs/revision_diaria.py` | APScheduler dentro del proceso a `ALERTAS_HORA`; ejecutable a mano con `uv run python -m app.jobs.revision_diaria --fecha AAAA-MM-DD`. |

`app/clock.py`: **todo** lo que dependa del día pide la fecha a un `Reloj` (ADR-003).

## Modelo de datos (modelo de clases del análisis)

Usuario · Proveedor · Pedido · LineaPedido · Producto · GrupoFuncional · Marca · Lote · Envase,
enums `EstadoEnvase {en_stock, fuera_de_stock}` y `MotivoRetirada {caducado, agotado, deterioro}`.

Operaciones derivadas → funciones de dominio:
- `fecha_limite_uso(envase)` — REGN-001: la más próxima entre caducidad del lote y apertura + validez.
- `existencias(producto)` — REGN-010: envases en stock × unidades por envase, nunca negativas.
- `importe(pedido)`, `importe_total(pedido)` (= importe + gastos de envío), `subtotal(linea)`.

Añadidos respecto al modelo de clases (ADR-005):
- `Proveedor.pedido_minimo` (RQF-014, pantalla 08).
- `Alerta` (tipo, umbral, envase o grupo, fecha de envío): para no repetir avisos ya enviados
  (excepción "Sin umbrales nuevos" de CU-005/CU-007) y mostrar la hora del último envío (pantalla 01).

## Estados (diagramas de estado del análisis)

- **Envase:** en stock (vigente → aviso 30 d → aviso 15 d → aviso 3 d → caducado) → retirado. Se permiten
  saltos entre estados de vigencia. Un caducado sigue en existencias hasta que se retira.
- **Pedido:** Sugerido (editable) → Descartado | PendienteDeRecibir (fecha de realización) → Recibido
  (fecha de entrega) | Cancelado.
- **Producto / grupo:** SinStock (0 unidades) | StockBajo (suma del grupo por debajo del mínimo, REGN-014) | ConStock.

## Compra sugerida (simplificada, ADR-004)

1. Entran los grupos con stock bajo y los productos con envases dentro de umbral de caducidad (REGN-012).
2. Por grupo: el producto preferido; si no hay, el de menor último precio conocido (REGN-006).
3. Cantidad: los envases necesarios para superar el stock mínimo del grupo.
4. Se agrupa por el proveedor del último precio pagado (no hay catálogos web: REST-003).
5. Por proveedor: progreso hacia el pedido mínimo y portes si no se alcanza (REGN-007).
6. Nada se guarda hasta "Aceptar compra" (REGN-008); los pedidos aceptados comparten fecha de realización (REGN-017).

El detalle se acordará en `docs/plans/` antes de implementarlo.
