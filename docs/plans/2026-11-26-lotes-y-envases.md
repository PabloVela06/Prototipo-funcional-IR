# Plan · Lotes y envases (`ent-01`)

- **Estado:** cerrado (2026-11-26, `ent-01` con `passes: true`)
- **Funcionalidad:** `ent-01` · registrar una entrada sin pedido (CU-001, excepción «Sin pedidos
  pendientes»; REGN-010, REGN-011, REGN-009, RQF-003, RQI-005, RQI-006).
- **Fecha:** 2026-11-26. Pantalla 04 (Figma `3:309`) y diálogo «Entrada sin pedido» (`105:1014`).

## Por qué un plan

`ent-01` define `Lote` y `Envase`, el modelo del que dependen `ent-02`, `env-01`, `env-02`, `cad-01`,
`inv-01`, `inv-02`, `alert-01` a `alert-03` y `compra-01`. Un error de diseño aquí se paga en todas.
Además es la primera funcionalidad con fechas del `Reloj` (ADR-003) y existencias calculadas.

## Alcance

**Entra:** el diálogo «Entrada sin pedido» (un producto, un proveedor **opcional**, un lote, una
caducidad, un número de envases y la fecha de entrega), con resumen antes de confirmar, aviso de lote caducado, validación, y el botón
«Escanear QR» deshabilitado. Las existencias reales sustituyen el 0 provisional del Catálogo.

**No entra** (decidido el 2026-11-26):
- Selector de pedido, líneas, «Cerrar como incompleto» y recepción en varios envíos: `ent-02`.
- Lectura del QR (fuera del MVP, ADR-004).
- Datos de demostración (`app/db/seed.py`): se aplazan hasta `inicio-01`, cuando también haya pedidos.
- Varios lotes en una sola entrada: se registran en varias entradas.

## Modelo (`app/db/models.py`)

```
Lote   (id, numero, caducidad: date, fecha_recepcion: date, producto_id → Producto,
        proveedor_id → Proveedor | None)
Envase (id, lote_id → Lote, estado: EstadoEnvase, fecha_apertura: date | None,
        motivo_retirada: MotivoRetirada | None)
EstadoEnvase     = en_stock | fuera_de_stock
MotivoRetirada   = caducado | agotado | deterioro
```

- `proveedor_id` es opcional (decisión del usuario, 2026-11-26): CU-001 y RQF-003 lo mencionan en la
  entrada sin pedido, aunque RQI-006 no lo lista ni el Figma `105:1014` lo muestra. El diálogo añade un
  selector «Proveedor» opcional; en un pedido (`ent-02`) el proveedor lo da el pedido.
- Cada envase es una fila propia: se abrirán y retirarán uno a uno (`env-01`, `env-02`).
- `fecha_apertura` y `motivo_retirada` se crean ya, nulos y sin usar. Motivo: ADR-002 (SQLite sin
  migraciones) solo crea tablas nuevas; añadir columnas después obligaría a borrar `var/madeja.db` en
  cada funcionalidad.
- `Lote.linea_pedido_id` (RQI-006, «si llegó por un pedido») **no** se crea ahora: lo añade `ent-02`,
  que sí obliga a borrar la base de datos de desarrollo una vez (avisarlo en su cierre).
- Sin unicidad por (producto, número de lote): cada envío es su propio lote con su fecha de recepción
  (ADR-007). Restringirlo sería inventar un requisito.
- La fecha límite de uso (REGN-001) no se guarda: se calcula (`app/domain/stock.py`, `env-01`/`cad-01`).

## Dominio (`app/domain/stock.py`, nuevo)

Funciones puras, sin base de datos ni web; reciben `hoy` del `Reloj`.

```python
existencias(envases_en_stock: int, unidades_por_envase: int) -> int        # REGN-010, nunca < 0
parse_fecha(texto: str) -> date | None                                     # dd/mm/aaaa estricto
validar_entrada(*, producto, proveedor, lote, caducidad, envases, recepcion,
                productos_validos, proveedores_validos, hoy) -> DatosEntrada
    # DatosIncorrectos(campos) en orden del formulario:
    #   producto, proveedor (solo si se indica uno que no existe), lote, caducidad, envases, recepcion
    # LoteCaducado si caducidad < hoy (hoy es válido)
```

- Los errores se evalúan en este orden: datos incorrectos antes que caducado (una fecha mal escrita no
  es una fecha caducada).
- `DatosIncorrectos` ya existe en `app/domain/errores.py`.

## Acceso a datos (`app/db/stock.py`, nuevo)

- `registrar_entrada(sesion, datos) -> Lote`: crea el lote y sus N envases «en stock» en una sola
  transacción.
- `envases_en_stock_por_producto(sesion) -> dict[int, int]`: una consulta agregada, no una por producto.
  El Catálogo multiplica por las unidades por envase con `existencias()`.

## Flujo web (`app/web/routers/entradas.py`, nuevo)

| Ruta | Qué hace |
|---|---|
| `GET /entradas/nueva` | Pantalla 04: cabecera con «Entrada sin pedido» y «Escanear QR» (`disabled`); aviso «No hay pedidos pendientes de recibir». |
| `POST /entradas/revisar` | Valida. Si hay errores o lote caducado → 422 con el diálogo abierto en el paso 1. Si no → muestra el **resumen** («Se darán de alta 3 envases en 1 lote»), sin registrar nada. |
| `POST /entradas/corregir` | «Volver» desde el resumen: reabre el paso 1 con lo escrito. |
| `POST /entradas` | «Registrar entrada»: **revalida** (no se fía del resumen) y registra; 303 a `/entradas/nueva` con el aviso «300 u. (3 envases)». |

- El resumen lleva los datos en campos ocultos; la confirmación revalida todo, así que nada de lo que
  llegue por ahí se acepta sin comprobar.
- Botones: paso 1 «Continuar» y «Cancelar»; resumen «Registrar entrada» y «Volver». Lote caducado:
  aviso con «Descartar lote» (cierra el diálogo sin registrar nada) y el campo de fecha para corregir.
- Fecha de entrega: obligatoria, por defecto `hoy` del `Reloj`; sin más restricción que ser válida. Se
  llama «Fecha de entrega» como en el Figma (decisión del usuario, 2026-11-26) y se guarda como
  `Lote.fecha_recepcion` (RQI-006, CU-001 paso 3). No confundir con la fecha de entrega de un pedido
  (REGN-015).
- Los diálogos siguen el patrón de `static/js/dialogos.js` (`<dialog>` con `data-abierto`) y las macros
  de `templates/components/campo.html`.

## Catálogo

`app/web/routers/catalogo.py` (`_pagina`) sustituye `existencias = 0` por
`existencias(envases_en_stock, unidades_por_envase)`, tanto en la tabla de grupos (suma de sus
productos) como en la de productos por marca. El estado del grupo pasa a calcularse con las
existencias reales (`estado_grupo`).

## Tests (ver el plan aprobado en `/siguiente`)

`tests/unit/test_stock.py`, `tests/integration/test_entradas.py` y `tests/e2e/test_entradas_e2e.py`.
Los tests de `cat-01` y `cat-02` que esperan «0 u.» siguen valiendo mientras no haya entradas.

## Orden de trabajo

1. Tests en rojo (unitarios, integración, E2E).
2. Modelo y dominio (`stock.py`) hasta verde los unitarios.
3. Acceso a datos y router; resumen y avisos.
4. Catálogo con existencias reales.
5. `check`, `e2e`, capturas comparadas con `105:1014` y `3:309`, `verificador`, `/handoff`.

## Preguntas abiertas para el equipo (no bloquean)

- RQI-006 no incluye el proveedor del lote y el diálogo `105:1014` no tiene el selector «Proveedor»: la
  implementación lo añade como opcional. ¿Se actualizan RQI-006 y la maqueta?
