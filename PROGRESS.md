<!--
Cómo escribir en este archivo (apuntes de Harness Engineering):
- Hechos, no narrativa: "el COUNT tarda 300 ms", no "estuve mirando el rendimiento".
- Concreto: rutas de archivo, comandos, cifras, ids de funcionalidad, códigos de PROTEUS.
- Honesto con la verificación: "tests escritos; no pasan: X", nunca "casi terminado".
- Sin duplicar el diff: el qué está en git; aquí, el porqué y lo que queda.
Reglas: "Estado actual" se reescribe entero en cada cierre (/handoff). Nunca se borran entradas de
"Decisiones vigentes" ni de "Descartado". El historial va de la más reciente a la más antigua, una
entrada por sesión. Los hooks dependen de los títulos de sección «Estado actual» e «Historial»:
no los cambies (scripts/check_progress.py lo comprueba en make check).
-->
# Progreso

## Estado actual
_Actualizado: 2026-11-27, cierre de `ent-02` en modo autónomo (`base-01`, `cat-01`..`cat-05`, `prov-01`, `ent-01`, `inv-01`, `inv-02`, `env-01`, `env-02`, `cad-01`, `perfil-01`, `alert-01`..`alert-04`, `inicio-01`, `compra-01`, `compra-02`, `compra-03`, `ped-01`, `ent-02` cerradas; 24/24)_

- **En curso:** nada a medias. `ent-02` cerrada en esta sesión (plan en `docs/plans/auto/2026-11-27-ent-02.md`): 24/24 con `passes: true`. Antes: `ent-02` en curso; 23/24 con `passes: true` (`ped-01` cerrada en la sesión anterior; plan en `docs/plans/auto/2026-11-27-ped-01.md`). Antes: 22/24 con `passes: true` (`compra-03` cerrada en la sesión anterior; plan en `docs/plans/auto/2026-11-27-compra-03.md`). Antes: 21/24 (`compra-02` cerrada; plan en `docs/plans/auto/2026-11-27-compra-02.md`). Antes: 20/24 (`compra-01` cerrada en la sesión anterior; plan en `docs/plans/auto/2026-11-27-compra-01.md`). Antes: 19/24 (`base-01`, `cat-01`, `cat-02`, `prov-01`,
  `ent-01`, `cat-03`, `cat-04`, `cat-05`, `inv-01`, `inv-02`, `env-01`, `env-02`, `cad-01`, `perfil-01`, `alert-01`, `alert-02`, `alert-03`, `alert-04`, `inicio-01`).
- **Estado del repo:** tras `ent-02`: `check` según el informe del implementador (581 tests, +22; el cierre no lo re-ejecutó) y `e2e` en verde (25 passed). Nuevos: `app/domain/recepcion.py` (validación pura), `Lote.linea_id` (columna nueva, FK nullable a `LineaPedido`), `app/db/pedidos.py` (`obtener_pendiente`, `registrar_recepcion`, `pedidos_de_producto`), `POST /entradas/pedido` (botones `accion` de un único formulario), `templates/entradas.html`, `templates/producto.html` con «Pedidos en los que aparece». Captura `var/capturas/ent-02.png` **no comparada con el nodo Figma 3:309** (solo `get_metadata`): **pendiente de revisión humana** (nota del verificador). Estado anterior: tras `ped-01`: `check` en verde (559 tests) y `e2e` en verde (24 passed), según el informe del implementador (el cierre no los re-ejecutó). `app/domain/pedidos.py` (`estado_pedido`, agrupación, importes, filtros, ficha de proveedor), `app/db/pedidos.py` (`historial`; `pendientes_de_recibir` lee `Pedido.fecha_entrega IS NULL`), `LineaPedido.envases_recibidos` (columna nueva), `app/web/routers/pedidos.py`, `templates/pedidos.html`, `static/js/pedidos.js` y `templates/proveedores.html`. Captura `var/capturas/ped-01.png` **no comparada con el nodo Figma** (solo `get_metadata`): **pendiente de revisión humana** (nota del verificador). Estado anterior: `check` en verde (544 passed; ruff, formato, mypy y validadores) y `e2e` en verde (23 passed) tras `compra-03`: `app/domain/compra.py` (`CambioLinea`, `Aviso`, `editar`, `con_edicion`), `app/db/models.py` (`Pedido`, `LineaPedido`, con importes en céntimos), `app/db/compra.py::registrar_compra` (registro atómico en una transacción), `POST /compra-sugerida` (`accion` = `actualizar`, `quitar:<id>`, `aceptar`, `descartar`) en `app/web/routers/compra.py`, `templates/compra.html` y estilos en `static/css/componentes.css`. Capturas `var/capturas/compra-03.png` y `compra-03-registrada.png`. Nodo Figma 3:688 no comparado nodo a nodo: **pendiente de revisión humana** (nota del verificador). Estado anterior: `check` en verde (529 passed; ruff, formato, mypy y validadores). `e2e` en verde (22 passed, incluido `test_compra_sugerida_e2e` ampliado con el reparto). Compra-02 (CU-009 pasos 3-6; RINT-004, REST-003, REGN-007): `app/domain/compra.py` (`CondicionesProveedor`, `Pedido`, `repartir`, `precio_minimo`, `con_reparto`), `app/db/compra.py::consultar_proveedores` (devuelve condiciones y caídos; nada se guarda), `templates/compra.html` con bloques `section.pedido` por proveedor y `footer.pie-compra`, estilos `.pedido*` y `.pie-compra` en `static/css/componentes.css`. Captura en `var/capturas/compra-02.png`; el nodo Figma 3:688 no se comparó (pendiente de revisión humana). No registra pedidos (REGN-008). Compra sugerida (`compra-01`): `app/domain/compra.py` (`sugerir`, `LineaSugerida`, `no_disponibles`), `app/db/compra.py` (`precios_minimos`), `app/integrations/catalogo.py` (`CatalogoProveedores`/`CatalogoPrueba`, datos en `app/integrations/catalogo_prueba.json`), `app/web/routers/compra.py` y `templates/compra.html`; `compra` ya es pantalla real. Captura en `var/capturas/compra-01.png`, sin comparar píxel a píxel con el Figma. No registra pedidos (REGN-008). Inicio (`inicio-01`) ya tiene panel: indicadores, lista de alertas, pedidos pendientes y bloque de avisos (`app/domain/inicio.py`, `app/web/routers/inicio.py`, `templates/inicio.html`); captura en `var/capturas/inicio-01.png`. La revisión diaria corre sola en la app: `app/jobs/planificador.py` (APScheduler, `PLANIFICADOR`). Pantallas reales: `/` (Inicio),
  `/inventario`, `/productos/{id}` (ficha con «Abrir» y «Retirar» por envase; sin editar
  ni pedidos), `/catalogo`, `/grupos/{id}`, `/proveedores`, `/entradas/nueva` (solo «Entrada sin pedido»),
  `/caducidades` (registro de caducidades: pestañas, búsqueda, «Retirar»/«Ver ficha» e impresión) y `/perfil`
  (datos del usuario y correo de alertas); las otras 2 rutas del menú son páginas marcador. Modelos: `GrupoFuncional` (con `producto_preferido_id`),
  `Marca`, `Producto`, `Proveedor`, `Lote` y `Envase` (con `fecha_apertura`, `motivo_retirada` y `fecha_retirada`).
  La revisión diaria (`app/jobs/revision_diaria.py`) ya avisa de caducados (umbral 0, CU-006) además de los escalonados, y de stock bajo por grupo (CU-007, tabla `alertas_stock`).
- **Siguiente paso:** no quedan funcionalidades con `passes: false` en `feature_list.json` (24/24); `ent-02` era la última. Antes de otra tanda: resolver «Pendiente de aplicar» (borrar `var/madeja.db` y `make seed`) y las revisiones humanas de capturas. Pistas del informe de `ent-02`: `app/domain/recepcion.py` (validación pura), `registrar_recepcion` en `app/db/pedidos.py`, patrón `accion=` de un formulario único (`/entradas/pedido`), `pedidos_de_producto` para listados por producto. Pistas (ya aplicadas en ent-02) del informe de `ped-01`: `ent-02` debe incrementar `LineaPedido.envases_recibidos`, fijar `Pedido.fecha_entrega` y enlazar desde `/entradas/nueva?pedido=<id>`; reutilizar `app/db/pedidos.historial` y `PedidoHistorial`; `Lote.linea_pedido_id` obliga a borrar `var/madeja.db` (ADR-002). Pistas anteriores ya aplicadas en ped-01 (`compra-03`): `ped-01` lee `app.db.models.Pedido`/`LineaPedido` (`proveedor`, `lineas`, `fecha_realizacion`, `fecha_entrega`, `gastos_centimos`; importe de línea = `envases * precio_centimos`); `app/db/pedidos.py::pendientes_de_recibir` sigue devolviendo `[]` y debe consultar `Pedido.fecha_entrega IS NULL`; `ent-02` creará `Lote.linea_pedido_id` hacia `LineaPedido`. La compra = pedidos con la misma `fecha_realizacion`. Pistas del informe de `compra-02`: `app/domain/compra.py::Pedido` y `Sugerencia.pedidos` traen proveedor, líneas (con `precio` del proveedor y `subtotal`), importe, gastos y total; la aceptación (compra-03/04) puede convertirlos en pedidos registrados. `templates/compra.html` ya tiene un bloque `section.pedido` por proveedor y `footer.pie-compra`, donde van los botones y los envases editables. La fecha de realización común (REGN-017) y el modelo `Pedido` registrado aún no existen. `CatalogoPrueba` y el seed siguen sin alinear. Pistas del informe de `compra-01`: `app/integrations/catalogo.py` ya devuelve `pedido_minimo` y `gastos_envio` por proveedor; `app/db/compra.py::precios_minimos` descarta ahora los datos por proveedor y silencia `PaginaNoDisponible` (compra-02 debe conservar el precio por proveedor, avisar del proveedor caído y repartir); `app/domain/compra.py::sugerir` produce `LineaSugerida` y `no_disponibles`; `templates/compra.html` es una tabla simple que compra-02 sustituye por bloques por proveedor. `catalogo_prueba.json` usa nombres de la demo de tests: alinear con el seed cuando exista. Proveedores del JSON: «fresco podología», «podomed», «sanitrade» (caído). Pistas del informe de `inicio-01`: la funcionalidad de pedidos implementa `app/db/pedidos.py::pendientes_de_recibir` y `PedidoPendiente` (`app/domain/inicio.py`), y consume `/entradas/nueva?pedido=<id>`. Patrón de filas de alerta: clases `.alerta*` en `static/css/componentes.css`. Pistas del informe de `alert-03`: `compra-01` parte de `AlertaStock.grupo_id`. Pistas del informe de `alert-04`: si se quiere un botón de «Revisar ahora», llamar a `app.jobs.planificador.revision_programada(cfg, reloj)`. Pistas del informe de `alert-02`: las alertas
  vigentes con `app/db/alertas.py::pendientes_de_envio` ampliado a una consulta de todas las alertas de envases en
  stock; las de `umbral == 0` son los caducados y llevan «Retirar» (CU-004, ruta de `inv-02`). alert-04: el
  planificador debe llamar a `ejecutar(cfg, reloj.hoy())`. Pistas de `alert-01`: reutilizar `app/domain/alertas.py`
  (`EnvaseRevisable`, `umbral_alcanzado`) y `app/jobs/revision_diaria.py::revisar`. Las alertas pendientes se leen con
  `app/db/alertas.py::pendientes_de_envio`. Pistas del informe de `perfil-01`: el destinatario de los avisos es
  `Perfil.correo` vía `app/db/perfil.py::obtener`; la comparación de plazos 30/15/3/0 con `fecha_limite_uso` está en
  `app/domain/inventario.py`. Pistas del informe de `cad-01`: `envases_en_stock` (`app/db/stock.py`) y
  `fecha_limite_uso`/`estado_caducidad` (`app/domain/inventario.py`) ya calculan los envases caducados y
  próximos (≤ 30 días): reutilizables por Inicio (`inicio-01`). El marcador de `/caducidades` ya no existe (`app/web/routers/marcadores.py`).
- **Bloqueos:** ninguno.
- **Pendiente de aplicar:**
  0. Permisos de `/autonomo N push` (`git push*` fuera de `deny` y `git push -u origin autonomo/*` en
     `allow`): ya aplicados por el usuario en `.claude/settings.json` (commit `0362bfa`). Falta el remoto (3).
  0. Usuario: `Envase.fecha_retirada` (nueva en `inv-02`) obliga a borrar `var/madeja.db` si es anterior
     (ADR-002, sin migraciones); luego `make seed`.
  1. Equipo: rehacer en PROTEUS las imágenes del diagrama de estados de pedido y del diagrama de
     clases (ADR-007). Detalle en `informes/2026-11-26-cambios-proteus-y-figma.md`.
  2. Usuario: guardar en PROTEUS y hacer commit y push del repo del equipo (OBJN-003, trazas de
     REGN-018, RQF-022 y RQNF-003, imágenes de las maquetas); `make doctor` avisa de cambios sin commit.
  3. Usuario: **no hay remoto configurado** (`git remote -v` vacío), así que `/autonomo N push` informaría
     y no subiría nada: `git remote add origin <url>`. Después, integrar el trabajo: `main` sigue en
     `cat-03` (`561a635`) y todo lo posterior está en la rama `autonomo/2026-11-27-0023` (13 commits por
     delante; contiene a `autonomo/2026-11-26-2302`): `git switch main && git merge --ff-only
     autonomo/2026-11-27-0023`, y `git push -u origin main`.
  4. `ent-02` añadirá `Lote.linea_pedido_id` a una tabla existente: obligará a borrar `var/madeja.db`
     (ADR-002, sin migraciones). Si tienes una `var/madeja.db` anterior a `cat-04`, bórrala ya.
  5. Modo autónomo probado en dos tandas reales (6 y 5 funcionalidades, sin intervención). Antes de otra
     tanda, integrar la rama anterior en `main` (3) o encadenar la nueva sobre ella. Un `/autonomo 8 push`
     quedó interrumpido por el usuario durante la preparación: no se lanzó nada.
  6. `perfil-01`: tabla `perfil` nueva (la crea `create_all`); no hay nada que aplicar.
  7. `alert-01`: tabla `alertas` nueva (la crea `create_all`); no hay nada que aplicar. Para alert-04, el
     planificador debe llamar a `app.jobs.revision_diaria.ejecutar(cfg, reloj.hoy())`.
  8. `alert-03`: tabla `alertas_stock` nueva (la crea `create_all`); no hay nada que aplicar.
  9. `alert-04`: nada que aplicar. Opcional: añadir `PLANIFICADOR=1` al `.env` local (por defecto ya está activo).
  10. `inicio-01`: nada que aplicar (sin columnas nuevas). **Deuda:** el indicador y la lista de «pedidos pendientes de recibir» de Inicio valen 0 hasta que exista el modelo `Pedido` (lo crea `compra-04`/`ped-01`): `app/db/pedidos.py::pendientes_de_recibir` devuelve `[]` (nota del verificador).
  11. `compra-01`: nada que aplicar (sin columnas nuevas).
  12. `compra-02`: nada que aplicar (sin columnas nuevas). **Pendiente de revisión humana:** la captura `var/capturas/compra-02.png` no se comparó con el nodo Figma 3:688 (nota del verificador; se siguió `docs/analisis.md`).
  13. `compra-03`: tablas nuevas `pedidos` y `lineas_pedido` (las crea `create_all`); nada que aplicar. **Pendiente de revisión humana:** las capturas `var/capturas/compra-03.png` y `compra-03-registrada.png` no se compararon con el nodo Figma 3:688 (nota del verificador).
  14. `ped-01`: columna nueva `LineaPedido.envases_recibidos`: **borrar `var/madeja.db`** (ADR-002, sin migraciones) y luego `make seed`. Ya borrada en el entorno del implementador; nada más que aplicar. **Pendiente de revisión humana:** la captura `var/capturas/ped-01.png` no se comparó con el nodo Figma (nota del verificador).
  15. `ent-02`: columna nueva `Lote.linea_id` (FK nullable a `LineaPedido`; el punto 4 decía `linea_pedido_id`, nombre que no se usó): **borrar `var/madeja.db`** (ADR-002, sin migraciones) y luego `make seed`. Pendiente de aplicar por el usuario. **Pendiente de revisión humana:** la captura `var/capturas/ent-02.png` no se comparó con el nodo Figma 3:309 (solo `get_metadata`; nota del verificador).

- **Preguntas para el equipo:**
  1. Afecta a `inicio-01`: la maqueta de Inicio (`2:4`) muestra la fecha larga («Miércoles, 11 de
     noviembre de 2026») y el análisis exige `dd/mm/aaaa`. ¿Se corrige la maqueta?
  2. Afecta a todas las pantallas: Inter no está cargada como fuente web y se usa la de sistema. ¿Se
     empaqueta Inter en `static/fonts/` para igualar el Figma?
  3. Afecta a `cat-01` (ya cerrada) y a la maqueta: el diálogo «Nuevo grupo» (`105:1199`) y la tabla de
     diálogos del análisis piden también stock mínimo (el Figma, además, producto preferido) y el
     Figma dice «Un grupo necesita al menos un producto», lo que contradice CU-015 pasos 1-6 (grupo sin
     productos, sin stock mínimo). Se implementó solo el nombre. ¿Qué es lo correcto?
  4. Afecta a `cat-02` (ya cerrada) y a la maqueta: la pantalla 09 (`5:756`) no tiene botón «Nuevo
     producto» (el análisis lo sitúa en Inventario y en Grupo) y el diálogo (`105:1160`) usa un
     selector para la marca, que no permite la excepción «Marca no registrada» de CU-010. Se añadió el
     botón al Catálogo y la marca se escribe con sugerencias. ¿Se corrige la maqueta?
  5. Afecta a `ent-01` (ya cerrada), RQI-006 y la maqueta: la entrada sin pedido admite un proveedor
     opcional (`Lote.proveedor_id`, CU-001 y RQF-003 lo mencionan), pero RQI-006 no lo lista y el
     diálogo `105:1014` no tiene el selector. ¿Se actualizan RQI-006 y la maqueta?
  6. Afecta a `cat-04` (ya cerrada) y a la pantalla 11 (`15:1147`): el Figma tiene un único «Guardar
     cambios» para nombre, mínimo y producto preferido. Se implementó un botón extra «Guardar
     preferencia» (endpoint propio) porque un único guardado obligaría a reinterpretar el mínimo vacío
     de CU-011. ¿Se unifica en un solo botón o se acepta el segundo?
  7. Afecta a `cat-05` y `cat-04` (cerradas) y a la pantalla 11 (`15:1147`): `cat-05` añade a la
     pantalla del grupo el botón «Renombrar», la columna «Quitar del grupo» (selector de destino), la
     tarjeta «Añadir producto al grupo» y «Eliminar grupo» (diálogo), que el Figma no muestra. ¿Se
     unifican los botones de guardado (Guardar cambios, Renombrar, Guardar preferencia) y se dibujan
     en el Figma las acciones de trasladar?
  8. Afecta a `inv-01` (cerrada) y a la maqueta `2:181`: el Figma tiene «Nuevo producto» en la cabecera
     de Inventario (el análisis dice que abre el formulario de alta), pero ningún paso de `inv-01` lo
     pide y el diálogo vive en el Catálogo (`cat-02`). No se implementó. ¿Debe abrir el diálogo del
     Catálogo desde Inventario?
  9. Afecta a `inv-01` (cerrada), `ent-01` y al Figma: el paso 2 de `inv-01` exige «300 uds (3 env.)»,
     mientras que el Figma (`2:181`) muestra «50 u. · 1 envase» y `base-01` fijó «300 u. (3 envases)»
     (`existencias_texto`). Se siguió el paso (`existencias_compacto`). ¿Qué formato es el correcto?
  10. Afecta a `inv-02` (cerrada) y RQI-005: RQI-005 no lista la fecha de retirada de un envase, pero el
     paso 2 de `inv-02` y el Figma (`2:495`) la muestran. Se añadió `Envase.fecha_retirada`. ¿Se actualiza
     RQI-005?
  11. Afecta a `env-01` (cerrada) y a la maqueta del diálogo «Abrir envase» (`105:1063`): el Figma
     rotula el aviso de otro envase abierto «(regla pendiente de confirmar)» y lo muestra siempre,
     pero REGN-013 ya existe en requisitos. Se mostró el aviso solo cuando hay otro envase abierto y sin
     ese rótulo. ¿Se corrige la maqueta? (El Figma también muestra la capacidad en el nombre del
     producto, «Clorhexidina 2 % 250 ml»; el modelo no la tiene y se usa «nombre marca».)
  12. Afecta a `cad-01` (ya cerrada) y a la pantalla 05 (`3:508`): ¿las pestañas deben contar los envases
     tras aplicar la búsqueda? Se dejó sin afectar (los contadores cuentan todo el stock).
  13. Afecta a `cad-01` (ya cerrada) y a la pantalla 05: el Figma solo muestra envases a ≤ 30 días en la
     primera pestaña. Se asumió el umbral de 30 días de ADR-005. ¿Es correcto?
  14. Afecta a `perfil-01` (pantalla 10): ¿debe ser obligatorio el nombre? Se dejó libre (solo el correo es
     obligatorio) porque ningún documento fija otra regla.
  15. Afecta a `perfil-01` y al menú lateral: ¿el nombre/rol guardado debe verse en el menú? Hoy el menú
     sigue leyendo `config.USUARIO`.
  16. Afecta a `perfil-01`: ¿el código postal debe tener formato de 5 dígitos? Hoy es texto libre.
  17. Afecta a `alert-01`: si no hay correo en el perfil, ¿debe impedirse la revisión o basta con dejar las
     alertas pendientes? Hoy se generan y quedan pendientes.
  18. Afecta a `alert-01` y CU-005: ¿el reintento sin umbrales nuevos contradice «no se envía ningún correo» de
     la excepción de CU-005? Hoy, si hay pendientes de un fallo, se reenvían.
  19. Afecta a `alert-02` (CU-006) y al paso 1 del plan: el paso habla de «umbral de 0 días alcanzado» con
     límite 24/11 y hoy 25/11; ¿el día exacto del límite debe considerarse caducado? Hoy no lo es (el día
     siguiente sí).
  20. Afecta a `inicio-01` (paso 4) y a la pantalla de Inicio: sin modelo `Pedido` el indicador y la lista de pedidos pendientes están siempre a 0. ¿Se acepta hasta `compra-04`?
  21. Afecta a `inicio-01` (paso 5): ¿se guarda la hora real del envío (columna datetime) en vez de mostrar la hora programada `ALERTAS_HORA`? Hoy solo se guarda la fecha de envío.
  22. Afecta a `compra-01` (CU-009, REGN-012): ¿«supere» el stock mínimo es estricto (>) o «alcance» (≥)? Se asumió estricto.
  23. Afecta a `compra-01`: ¿qué cantidad debe sugerirse para un producto que entra solo por caducidad? Hoy 1 envase.
  24. Afecta a `compra-01` (CU-006): ¿los envases ya caducados deben contar como «próximos»? Hoy no.
  25. Afecta a `compra-02` (CU-009 paso 5): ¿«menor precio total» incluye los gastos de envío? Se asumió que sí.
  26. Afecta a `compra-02`: ¿el reparto puede mover un producto a un proveedor más caro solo para alcanzar el mínimo? Hoy solo ocurre si baja el coste total (portes incluidos).
  27. Afecta a `compra-02` y a la maqueta (Figma 3:688): ¿la maqueta fija el formato de la barra y los totales? No se comparó nodo a nodo.
  28. Afecta a `compra-03` (CU-014): ¿debe poder añadirse una línea a mano? Los pasos del contrato no lo piden; hoy solo se cambian cantidades, se quitan líneas y se mueven de proveedor.
  29. Afecta a `compra-03` (CU-014): tras aceptar, ¿debe redirigirse al historial de pedidos (ped-01)? Hoy se muestra la confirmación en la propia pantalla.
  30. Afecta a `compra-03`: ¿se quiere protección contra el doble envío al recargar tras aceptar? Hoy el POST no tiene protección.
  31. Afecta a `ped-01` y a `ent-02` (REGN-015): ¿el cierre «Cerrado incompleto» lo decide un botón de ent-02? Hoy el estado se deriva de `envases_recibidos` y `fecha_entrega`.
  32. Afecta a `ped-01` (CU-013): el caso de uso cita filtrar por fechas, pero los pasos no lo piden; se dejó fuera. ¿Se añade?
  33. Afecta a `ent-02` (CU-001, REGN-015): ¿qué debe pasar si se reciben más envases de los pedidos? Hoy se rechaza la fila (no se inventa «sobre-recepción»).
  34. Afecta a `ent-02` y a la pantalla 04 de Figma (`3:309`): el Figma no muestra el paso de resumen y confirmación de envío incompleto como estado propio. Se muestra tras «Confirmar recepción» dentro de la misma pantalla. ¿Se dibuja en el Figma?

## Decisiones vigentes
- Stack Python monolítico, renderizado en servidor (ADR-001).
- SQLite sin migraciones mientras no haya datos reales (ADR-002).
- La app recarga los datos de demostración en cada arranque (`DATOS_DEMO_AL_ARRANCAR=1` por defecto;
  `0` los conserva), para simular siempre la compra sugerida; tests y E2E lo desactivan. Motivo:
  petición del usuario (2026-11-28). `reiniciar()` en `app/db/seed.py` desactiva las claves foráneas
  durante el borrado, porque grupo y producto se referencian entre sí (ADR-002).
- Reloj inyectable; prohibido `date.today()` fuera de `app/clock.py` (ADR-003).
- Alcance del MVP y lo que queda fuera (ADR-004).
- Inconsistencias de la documentación resueltas por el usuario (ADR-005, aceptada).
- Los datos de proveedores (precios, disponibilidad, pedido mínimo y gastos de envío) **no se
  introducen a mano**: salen de la web del proveedor. Versión definitiva: un agente de IA los lee.
  MVP: catálogo de prueba detrás de una interfaz (ADR-006). Motivo: los datos cambian.
- Avisos de caducidad a 30, 15, 3 y 0 días; si se saltan varios umbrales, solo se avisa del más
  próximo (ADR-005). Motivo: evitar avisos desfasados sin perder ninguno (CU-005).
- El contrato (`feature_list.json`) solo lo cambia un humano: se valida con
  `check_feature_list.py --permitir-cambios` y va en un commit propio que explica el cambio.
- Finales de línea LF en todo el repo (`.gitattributes`): bash falla con scripts CRLF.
- Las restricciones duras comprobables se verifican por máquina: tests de arquitectura (3, 4 y 6 de
  CLAUDE.md), trazabilidad con PROTEUS y hook pre-commit para todo el equipo. Motivo: una regla solo
  escrita depende de que el agente se acuerde (complemento a los apuntes de harness).
- Comando `/siguiente` para abrir cada funcionalidad (plan de tests aprobado antes de programar) y
  regla en CLAUDE.md que remite a él. Motivo: un hook de inicio solo inyecta texto y no puede preguntar
  ni esperar un OK; un comando evita duplicar el procedimiento.
- `make check` valida también la estructura de PROGRESS.md (`scripts/check_progress.py`). Motivo: un
  título roto deja a las sesiones nuevas sin estado sin que nada falle (pasó el 26/11).
- Un pedido puede recibirse en varios envíos; queda pendiente hasta completarse o cerrarse como
  incompleto (ADR-007). Motivo: decisión del usuario sobre la duda abierta de CU-001.
- Solo temperatura máxima (REST-009), marca preferente sin proveedor preferente (REST-010) y stock
  mínimo por grupo funcional (RQI-002/RQI-007), reaplicados tras la fusión. Motivo: decisiones del usuario.
- Contraseña del usuario (RQI-001): se mantiene en PROTEUS para el producto final; fuera del MVP (ADR-004).
- Las propuestas de cambio del contrato se escriben en `docs/propuestas/` con antes → después. Motivo:
  el usuario no podía revisar la propuesta en el código de un script.
- El plan de tests de `/siguiente` incluye siempre una columna "qué comprobará" por test (entrada →
  resultado). Motivo: el usuario valida el plan sin leer los nombres de los tests.
- Fechas en la interfaz como `dd/mm/aaaa`, también en la cabecera de Inicio, aunque el Figma use la
  fecha larga. Motivo: lo exigen el paso 4 de `base-01` y el análisis («Elementos comunes»).
- Importes con coma y dos decimales, sin punto de millar (`1000,00 €`). Motivo: decisión del usuario.
- Las 8 pantallas sin implementar responden con una página marcador (`marcador.html`) para que el
  menú navegue; cada funcionalidad la sustituye (`PANTALLAS_REALES`). Motivo: paso 2 de `base-01`.
- Usuario («Rafael Velázquez», Podólogo) y marca de la clínica como constantes en `app/config.py`
  hasta `perfil-01` (ACT-001). Motivo: único usuario; evita tabla y pantalla antes de tiempo.
- Los formatos (`euros`, `fecha`) y los datos del menú son de presentación y viven en `app/web/`.
  Iconos SVG del Figma en `static/icons/`, pintados con máscara CSS y `currentColor` (un archivo por
  icono). Motivo: el icono activo y el inactivo cambian de color.
- Persistencia con SQLAlchemy: `app/db/models.py` (modelos), `app/db/<entidad>.py` (acceso a datos) y
  `app/web/deps.py` (acceso tipado a `app.state`). Las reglas van en `app/domain/` como funciones
  puras; el router solo orquesta. Motivo: patrón para `cat-02` a `cat-05` y siguientes.
- Un grupo no puede repetirse sin distinguir mayúsculas ni espacios de más; los acentos cuentan
  («Antiseptico» ≠ «Antiséptico»). Se guarda además `clave` única en la base de datos. Motivo:
  decisión del usuario (CU-015 paso 4) y que dos peticiones simultáneas no creen el mismo grupo.
- Estado de grupo: «Sin existencias» (0 u.) antes que «Stock bajo» (suma < mínimo, REGN-014) y
  «Correcto». Motivo: `docs/arquitectura.md` lista SinStock primero; `cat-03` puede afinarlo.
- Diálogos con `<dialog>` nativo y `static/js/dialogos.js` propio, sin HTMX; formularios con POST y
  redirección 303; los errores se pintan en el servidor con el diálogo reabierto (`data-abierto`).
  Motivo: ninguna librería de terceros que vendorizar (restricción 7); `docs/arquitectura.md` decía HTMX.
- «Sin existencias» se pinta con `texto-secundario` y sin fondo, como «Correcto» en el Figma. Motivo:
  el Figma no define token gris de estado y no se inventan colores.
- Marcas y productos: `Marca` (clave única, como los grupos) y `Producto` (clave única nombre
  normalizado + marca); `crear_producto` registra la marca nueva y el producto en una transacción
  (todo o nada). Validación pura en `app/domain/productos.py` con el texto del formulario; los
  mensajes de error por campo viven en el router. Motivo: CU-010 pasos 3-4 y el paso 4 de `cat-02`.
- Alta de producto: validez en meses = entero > 0 y temperatura = entero en °C (puede ser negativo),
  ambos opcionales; no se crean grupos desde el diálogo. Motivo: decisión del usuario (dudas 3 y 5 de
  `cat-02`); REST-009 y RQF-021 no fijan el tipo.
- Catálogo: «Nuevo producto» en su cabecera y marca seleccionada por defecto = la primera por orden
  alfabético, vía `/catalogo?marca=<id>`. Motivo: no hay Inventario ni Grupo todavía; el Figma muestra
  la primera marca seleccionada.
- Macros de formulario en `templates/components/campo.html` (`campo_texto`, `campo_selector`):
  usarlas en los diálogos nuevos. Cada diálogo es un `<dialog>` con `data-abierto` para reabrirse con
  errores.
- Proveedores: `Proveedor` (clave única por nombre). La URL se acepta con o sin `https://`, se guarda
  con esquema y la ficha la muestra sin él; es válida con dominio con punto, sin espacios. Correo
  opcional con forma `a@b.c`; teléfono libre. `app/domain/errores.py` aloja `DatosIncorrectos`,
  compartido por productos y proveedores. Motivo: dudas 1 y 2 de `prov-01`; CU-012 «Datos incorrectos».
- La ficha de proveedor no incluye todavía «Pedidos» ni «Productos comprados» (Figma `4:806`): llegan
  con `ped-01`/`ent-02`. Sin URL, la ficha muestra un recuadro ámbar y el alta un aviso. Motivo: esos
  datos no existen aún; el paso 6 de `prov-01` solo pide correo, teléfono y URL.
- Un diálogo de edición se rellena con los datos guardados y, si falla, con lo escrito, dejando la
  ficha con los datos anteriores (CU-018 «Nombre en uso»). El diálogo de edición muestra la URL
  completa (con `https://`), no sin esquema como el Figma. Motivo: no perder un `http://` al guardar.
- Stock: `Lote` (sin unicidad por número de lote: cada envío es un lote, ADR-007; `proveedor_id`
  opcional) y `Envase` (una fila por envase; `fecha_apertura` y `motivo_retirada` creados ya, vacíos,
  porque ADR-002 no tiene migraciones). Existencias = envases en stock × unidades por envase
  (REGN-010); las de un grupo, la suma de las de sus productos (`app/domain/stock.py`).
- Entrada sin pedido en dos pasos: «Continuar» valida y muestra el resumen («Se darán de alta N
  envases en 1 lote»); «Registrar entrada» revalida y registra. Rutas: `/entradas/revisar`,
  `/entradas/corregir` y `/entradas`. Un lote caducado (caducidad anterior a hoy) solo se corrige o
  se descarta; hoy es válido. Fechas escritas `dd/mm/aaaa`; la fecha de entrega es obligatoria y por
  defecto hoy, y se llama «Fecha de entrega» como en el Figma. Motivo: pasos 3 y 5 de `ent-01`,
  CU-001; decisiones del usuario.
- `app/domain/valores.py` (`entero`) es el parseo compartido de enteros de formularios.
- Los datos de demostración (`app/db/seed.py`) se aplazan hasta `inicio-01`, cuando también haya
  pedidos. Motivo: decisión del usuario; no estaban en los pasos de `ent-01`.
- Modo autónomo (opt-in): `/autonomo N` es un comando de Claude (como `/siguiente` y `/handoff`) que
  implementa las N siguientes funcionalidades sin intervención. Un orquestador lanza, por cada una, un
  subagente `implementador` (contexto limpio; decide las dudas con la opción mínima y conservadora,
  requisitos y ADR por encima del Figma, y deja plan y decisiones en `docs/plans/auto/`), después el
  `verificador`, y él comprueba (solo `passes` de esa funcionalidad, `check`, bloqueos) y hace el
  commit con el hook `pre-commit` y `check-handoff.sh`. Trabaja en una rama `autonomo/AAAA-MM-DD-HHMM` y
  se detiene ante un bloqueo, 3 rechazos del verificador o un fallo que persiste. Motivo: decisión del
  usuario (debe ser un comando de Claude, no un script externo). El `implementador` no hace commit ni
  lanza al verificador (un subagente no puede lanzar otro): lo hace el orquestador.
  Argumento opcional `push` (`/autonomo N push`): autorización expresa del usuario para que el
  orquestador ejecute, una vez y al final, `git push -u origin <rama autonomo/...>` (nunca `--force`,
  `main` ni otra rama; si falla, informa sin insistir). Motivo: decisión del usuario, para no
  intervenir en la subida. Sin `push`, el `git push` sigue siendo del humano (restricción 10).
- Ahorro de contexto (2026-11-27): el hook de inicio ya no inyecta «Decisiones vigentes» ni
  «Descartado» (se consultan con Grep cuando hacen falta); PROGRESS.md conserva una sola entrada de
  Historial y el resto va a `docs/historial.md` (`scripts/archivar_historial.py`, que exige
  `check_progress.py`); los requisitos se leen de `docs/req/<código>.md` (`scripts/dividir_requisitos.py`,
  derivado de `docs/requisitos.md`; un test comprueba que está al día) y no del documento entero; del
  Figma se pide `get_metadata` y solo el frame `Contenido`; el implementador ejecuta tests dirigidos y
  `check`/`e2e` una sola vez; el cierre lo hace un subagente `cerrador` nuevo y barato (`model: haiku`)
  que solo lee el plan, en vez de reanudar al implementador; el orquestador comprueba con
  `check-handoff.sh --quick` para no repetir `check`; el verificador declara `model: sonnet`. Motivo:
  el coste por funcionalidad se disparó (3-4 sesiones por funcionalidad, PROGRESS.md de 43 KB,
  requisitos de 67 KB, la barra lateral del Figma en cada pantalla, tests repetidos en cada fase).
- Stock mínimo (CU-011): se edita en la pantalla del grupo (formulario con «Guardar cambios» y enlace
  «Cancelar» que descarta) y en la fila del Catálogo (`data-autoenvio`: se guarda con Enter o al
  salir del campo). Es un entero ≥ 0; el vacío, los negativos, los decimales (coma o punto) y el
  texto no son válidos; tras un error el campo conserva lo escrito y el valor guardado no cambia. 0 =
  sin avisos de stock bajo. El aviso por debajo del mínimo se muestra al guardar y no envía correo
  (lo hará `alert-03`). Reglas puras en `app/domain/grupos.py` (`validar_stock_minimo`, `stock_bajo`,
  `progreso`) y estado de producto en `app/domain/stock.py`.
- Pantalla 11: barra = existencias/mínimo con tope 100 % (ámbar con stock bajo, verde si cumple; sin
  barra con mínimo ausente o 0). Omite la fecha límite y las acciones de `cat-04`, `cat-05` e
  `inv-02`. Con 0 existencias el estado del grupo sigue siendo «Sin existencias» aunque haya stock bajo.
- Tokens de estado del Figma: `estado/gris-punto` (#8c9aa6) para «Sin existencias», `verde-punto`
  (#2e9e5b) para «Correcto» y «En stock», `rojo-borde` (#ebb8b2). `etiqueta_estado` deduce el tono del
  texto. Motivo: el Figma `15:1147` los define; sustituye al punto con `texto-secundario` de `cat-01`.
- Inventario (`/inventario`): estado de producto por proximidad de la próxima fecha límite con los
  umbrales de ADR-005 (Caducado si es anterior a hoy; Urgente 0-3 días; Próximo 4-30; Correcto), regla pura
  en `app/domain/inventario.py`. La próxima fecha límite es la caducidad de lote más cercana de los envases
  en stock: `env-01` debe ampliarla con apertura + validez (CU-003). Filtros por GET (`q`, `marca`,
  `estado`), combinados con Y; con filtro se ocultan los grupos sin coincidencias. Existencias de producto
  «N uds (M env.)» (literal del contrato). El producto enlaza a `/productos/{id}` (ficha de `inv-02`).
- Ficha de producto: fecha límite de uso por envase = la menor entre caducidad de lote y apertura + validez
  (REGN-001, `fecha_limite_uso`, fin de mes ajustado); lotes del más reciente al más antiguo; envases
  numerados por creación. `Envase.fecha_retirada` se creó ya (ADR-002) para que CU-004 la rellene.
- Apertura de envase (`env-01`): «otro envase abierto» = otro envase del mismo producto, en stock y con
  `fecha_apertura` (`hay_otro_envase_abierto`). La fecha de apertura no puede ser futura (hoy vale); sin
  validación contra la recepción del lote (ningún documento la pide). Éxito → redirección con `?abierto=`
  que pinta el aviso con la fecha límite.
- Retirada de envase (`env-02`): (a) el diálogo «Retirar envase» sigue el patrón de apertura: `GET ?retirar=id`
  pinta el diálogo, `POST /productos/{id}/envases/{envase_id}/retirar`, 303 a `?retirado=id` con aviso.
  (b) «Caducado» se evalúa contra hoy (límite < hoy), igual que `estado_caducidad`; tras el aviso de CU-004 el
  `confirmar=1` oculto respeta el motivo que el podólogo envíe. (c) Sin motivo preseleccionado en el selector.
  (d) Estilos de peligro: `.boton--peligro` y `.enlace--peligro` (tokens `estado-rojo-*`); `.enlace--peligro`
  debe ir después de `.enlace` en el CSS.
- Caducidades (`cad-01`): «próximos» = límite a ≤ 30 días (`DIAS_PROXIMO`, ADR-005) o ya caducado; plazo restante
  = `estado_caducidad` (con «Correcto» para > 30 días, también en «Todos en stock»); contadores de las pestañas
  independientes de la búsqueda; `?vista=` y `?q=` por GET; búsqueda sin tildes ni mayúsculas con `clave_nombre`
  sobre producto y número de lote; «Retirar» → `/productos/{id}?retirar={envase}` y «Ver ficha» →
  `/productos/{id}`; impresión con `.no-imprimir` y `@media print` en `static/css/layout.css`, imprime la pestaña
  activa; orden por (fecha límite, producto, lote, id).
- Perfil del usuario (perfil-01): tabla `perfil` con una única fila (id=1), creada al guardar por primera vez;
  mientras no exista, el formulario muestra el nombre de `config.USUARIO`. Alternativas descartadas: reutilizar
  la tabla de proveedores (no encaja) o guardar en `.env` (no es dato de negocio). Motivo: lo más pequeño.
- Perfil: solo el correo es obligatorio; `correo_valido` (`domain/proveedores.py`) se comparte con proveedores;
  el menú lateral sigue leyendo `config.USUARIO`; el código postal es texto libre.
- Revisión diaria (alert-01): modelo `Alerta` (tabla nueva, `create_all`) con envase_id, umbral, producto, lote,
  fecha_limite, dias_restantes, fecha_creacion y fecha_envio (nula = pendiente); producto y lote se copian al
  generarse. Solo se avisa de un umbral menor que el menor ya avisado del envase (cubre repetición, saltos y
  arranque tras apagado). El reintento envía todas las pendientes de envases en stock en un único correo, aunque
  no haya umbrales nuevos. Sin perfil o sin correo: se generan alertas, no se envía y quedan pendientes.
  Correo: `app/integrations/email.py` con `EnviadorArchivo` (`.eml` en `OUTBOX_DIR`) y `EnviadorSmtp` (sin probar
  contra servidor real), elegidos con `EMAIL_BACKEND`. La revisión (`app/jobs/revision_diaria.py`) se lanza a mano
  con CLI `--fecha`; su ejecución automática es de alert-04. Umbral 0 (caducado) queda fuera: lo trata CU-006.
- Caducado (alert-02, CU-006) = límite < hoy (`dias_restantes < 0`); el día del límite aún es válido, igual que
  `estado_caducidad`. Pendiente de confirmar con el equipo (pregunta 19).
- Caducado se persiste como `Alerta` con `umbral = 0` (sin columnas ni tabla nuevas); la regla «solo se avisa de un
  umbral menor que el menor ya avisado» evita repetirlo. «Caducado» no es atributo del envase (CU-006 paso 3).
- Un único correo por revisión mezcla próximas y caducadas; las caducadas llevan `[CADUCADO]` y la petición de
  retirada. El asunto pasa de «Caducidades próximas» a «Caducidades».
- Umbral 0 cuenta como prioridad alta (`umbral <= 3`). Reintento y panel idénticos a alert-01; un caducado retirado
  deja de enviarse.
- Stock bajo por grupo (alert-03, CU-007, REGN-014): tabla `alertas_stock` (grupo_id, grupo, existencias, stock_minimo,
  fecha_creacion, fecha_envio, fecha_resolucion). Alerta abierta = grupo avisado y aún bajo. Una revisión que ve el grupo
  repuesto cierra sus alertas abiertas (`fecha_resolucion`); si vuelve a bajar, se crea otra y se avisa de nuevo.
  Motivo: lo más pequeño que cumple «se mantienen en el panel» (CU-007 paso 5); `alertas` es por envase.
- Correo de stock bajo separado del de caducidades (asunto propio), con todas las alertas de stock pendientes de envío
  (incluye reintentos tras fallo; CU-007 «Fallo del correo»). Alertas pendientes de un grupo repuesto antes de enviarse:
  se cierran y no se envían. Sin perfil o sin correo: se generan y no se envía, como en alert-01.
- Existencias de grupo: reutilizan `existencias` y `existencias_de_grupo` de `app/domain/stock.py` (REGN-010/014).
  Mínimo 0 o ausente nunca genera aviso.
- `ResultadoRevision` gana `nuevas_stock` y `enviadas_stock` (por defecto 0); `error` recoge el primero de los dos correos.
- Ejecución automática (alert-04, RQNF-004, REST-004): `BackgroundScheduler` de APScheduler con cron a `ALERTAS_HORA`:00
  en `app/jobs/planificador.py`, arrancado y parado en el `lifespan` de `app/main.py` (`app.state.planificador`).
  `coalesce=True` y `misfire_grace_time` de 1 día para que un disparo retrasado (equipo suspendido) no se pierda.
  Usa el `Reloj` de la app. Los fallos del trabajo se registran con `logging` y no matan el planificador.
- `Config.planificador` (env `PLANIFICADOR`, por defecto activo; `0` lo apaga). Los tests de la suite lo desactivan
  en `tests/conftest.py`.
- Equipo apagado (alert-04, CU-005): sin recuperación al arrancar ni persistencia del último disparo. La siguiente
  revisión avisa solo del umbral más próximo por la lógica de `alertas_nuevas` (ya compara con el umbral avisado).
- Panel de Inicio (inicio-01, CU-005/006/007, RQF-012, REGN-001/014):
  - Alertas calculadas en vivo desde el inventario (`app/domain/inicio.py::panel`), no leídas de `alertas`/`alertas_stock`: los indicadores son correctos aunque la revisión no haya corrido.
  - Pedidos pendientes aislados en `app/db/pedidos.py::pendientes_de_recibir`, que devuelve `[]` hasta que exista `Pedido`. El test del paso 4 lo sustituye con `monkeypatch`.
  - Hora del último envío = `ALERTAS_HORA` (`app/db/alertas.py::ultimo_envio`), porque solo se guarda la fecha.
  - Cabecera con fecha `dd/mm/aaaa` (contrato de base-01); indicador «30 días» = envases no caducados con fecha límite ≤ 30 días; rojo ≤ 3 días, ámbar el resto.
  - «Sugerir compra» enlaza a `/compra-sugerida?grupo=<id>` (página marcador hasta `compra-01`); «Retirar envase» enlaza a `/productos/<id>?retirar=<envase>` (diálogo de env-02).
- Compra sugerida (compra-01, CU-009 pasos 1, 2, 4, REGN-006/012/018/008):
  (a) catálogo `CatalogoProveedores` (`consultar(clave_proveedor, claves_producto) -> DatosProveedor(precios, pedido_minimo, gastos_envio)`, ADR-006) creado ya en esta funcionalidad con `CatalogoPrueba` (JSON versionado) e inyectado en `app.state.catalogo` (los tests lo sustituyen). En compra-01 solo se usa el precio; pedido mínimo y gastos son de compra-02. Un proveedor sin URL o con catálogo caído se omite sin avisar.
  (b) «próximo a caducar» = `umbral_alcanzado(días)` no nulo (1-30 días, REGN-001); los caducados (CU-006) no entran.
  (c) un producto por grupo con stock bajo; los productos próximos entran además como línea propia con su motivo, fusionados si coinciden (REGN-012).
  (d) cantidad estricta «supere el mínimo»: `(mínimo − existencias) // unidades_por_envase + 1`, mínimo 1; producto que entra solo por caducidad = 1 envase.
  (e) precio de comparación = precio por envase; empate por nombre, luego id. Grupo sin productos disponibles, o producto próximo sin precio, → bloque «No disponibles para la compra» con motivo (REGN-018).
  (f) `?grupo=<id>` y `?producto=<id>` son solo filtros: aplican las mismas reglas.
  (g) pantalla: tabla simple de líneas y bloque de no disponibles; sin botones que registren nada.
  (h) Reparto (compra-02, CU-009 paso 5, REGN-007): búsqueda exacta sobre subconjuntos de proveedores con URL (2^P, P pequeño): cada línea va al proveedor más barato del subconjunto; coste = subtotales + gastos de envío de los pedidos bajo su mínimo; se elige menor coste, luego menos proveedores, luego nombre (`app/domain/compra.py::repartir`). Motivo: «menor precio total» incluye portes y «menor nº de proveedores» desempata de forma determinista.
  (i) Pedido mínimo alcanzado si importe ≥ mínimo (exacto = verde); mínimo 0 siempre alcanzado (barra al 100 %). Portes 0,00 € si alcanza el mínimo, si no los del proveedor; total = importe + portes.
  (j) La elección del producto sigue siendo de compra-01 (precio mínimo entre proveedores); el reparto solo decide el proveedor y fija `LineaSugerida.precio` al del proveedor asignado.
  (k) Proveedor caído = `PaginaNoDisponible` (incluye un proveedor ausente del JSON de prueba): aviso «No se puede leer la página de X; se continúa sin sus precios» mientras haya algo que reponer. `consultar_proveedores` (`app/db/compra.py`) devuelve `(condiciones, caídos)` y no guarda nada (REST-003).
  (l) `Pedido` y `Sugerencia.pedidos` no son pedidos registrados (REGN-008): CU-014 / compra-03 crea el modelo. Nada del catálogo se guarda; sin columnas nuevas. Nada disponible → mensaje de compra-01 ampliado con «No se ha registrado nada.»
- compra-03 (CU-014, REGN-008, REGN-015, REGN-017, REST-003): (a) la sugerencia no se guarda: el formulario lleva el estado (por línea: producto, envases, proveedor y los valores «anteriores» válidos) y `POST /compra-sugerida` regenera la base desde la BD y aplica los cambios; lo que no está en el formulario se descarta y lo que ya no es sugerible se ignora. (b) Modificar no vuelve a repartir: el proveedor de cada línea es el elegido; cambiar envases solo recalcula importes y portes (REGN-007). (c) Añadir líneas (CU-014 paso 2) queda fuera: no está en los pasos del contrato. (d) Mover: desplegable con los proveedores consultados (los caídos no); si el elegido no tiene precio del producto, aviso «proveedor sin precio» y se mantiene el anterior. (e) Aceptar con algún cambio rechazado en la misma petición no registra: se vuelve a mostrar con los avisos. (f) Modelo `Pedido` (proveedor, `fecha_realizacion`, `gastos_centimos`, `fecha_entrega` vacía = pendiente de recibir, REGN-015) y `LineaPedido` (producto, envases, `precio_centimos` congelado); importes en céntimos enteros; la compra son los pedidos con la misma fecha (REGN-017), sin tabla de compra. (g) Registro atómico en una transacción (`registrar_compra`): si falla, rollback y aviso «no se ha registrado ninguno». El resultado de aceptar/descartar se pinta en la respuesta del POST, sin redirección. Plan: `docs/plans/auto/2026-11-27-compra-03.md`.
- ped-01 (CU-013, REGN-015, REGN-017): (a) envases recibidos = columna `LineaPedido.envases_recibidos` (0 por defecto), que ent-02 incrementará. (b) Estado derivado en `app/domain/pedidos.estado_pedido`: sin fecha de entrega → Pendiente, o Parcial si recibidos > 0; con fecha → Entregado si recibidos ≥ pedidos, si no Cerrado incompleto. (c) Número `P-` + id con 4 dígitos. (d) Filtro en servidor (`q`, `estado`) sobre número, proveedor y productos; las fechas quedan fuera porque los pasos no las piden. (e) Desplegar con un JS mínimo (`static/js/pedidos.js`). (f) `pendientes_de_recibir` lee los pedidos sin `fecha_entrega`. (g) «Registrar entrada» enlaza a `/entradas/nueva?pedido=<id>`. Plan: `docs/plans/auto/2026-11-27-ped-01.md`.
- ent-02 (CU-001 con pedido, REGN-015, REGN-016, ADR-007): (a) acciones de la pantalla por `accion` en un único formulario (`POST /entradas/pedido`); nada se guarda salvo confirmar o cerrar; sin JS de negocio. (b) Elegir pedido por `GET /entradas/nueva?pedido=<id>`; pedido no pendiente o inexistente → 404; sin preselección. (c) `Lote.linea_id` nullable (vacía en la entrada sin pedido); lo recibido por línea sigue en `LineaPedido.envases_recibidos` (no se recalcula desde lotes). (d) Filas vacías ignoradas; error por campo `campo:línea:posición`; línea sin lotes = aviso, no error; sin lotes = error salvo al cerrar. (e) Exceso sobre lo pendiente de una línea → error por fila (no hay sobre-recepción). (f) Lote caducado = error en su fila; hoy es válido. (g) Confirmación solo si tras el envío queda pendiente; si completa el pedido, registra directamente. (h) Fecha de entrega = fecha de recepción del envío que lo completa, o la del formulario al cerrar; «Cerrar» registra los lotes escritos y no pide confirmación. (i) Cada lote lleva `proveedor_id` del pedido. (j) Aviso de éxito por redirección 303 con el estado actual del pedido. (k) Ficha de producto: «Pedidos en los que aparece» con todos los pedidos de ese producto. Plan: `docs/plans/auto/2026-11-27-ent-02.md`.

## Descartado
- Integrar graphify en el harness (2026-11-27): su `SKILL.md` pesa ~10.000 tokens y se carga cada vez
  que se invoca (más que todo lo que inyecta ya el hook de inicio, ~2.100); el código se extrae sin LLM
  pero los documentos y las imágenes sí gastan tokens; el repo es pequeño y el mapa de «dónde está cada
  cosa» ya cabe en `docs/arquitectura.md` (~1.100 tokens) más Grep; el grafo hay que mantenerlo al día
  tras cada funcionalidad; y la instrucción global de CLAUDE.md («si existe graphify-out/, trata toda
  pregunta como una consulta al grafo») redirigiría a los agentes al grafo en cada duda. Se retoma si el
  repo supera ~200 archivos o si las transcripciones muestran que las sesiones gastan mucho en explorar.
- Docker / devcontainer: un solo proceso con SQLite que debe ejecutarse en el PC Windows de la clínica
  (RINT-005, RQNF-005). No aporta nada.
- React / Tailwind: requieren Node y un segundo `make check` (ADR-001).
- `jq` en los hooks: no está instalado en Windows; se usa Python, que ya es obligatorio.
- Precios y pedido mínimo introducidos a mano (REST-003): los datos de los proveedores cambian; el
  usuario confirma que REST-003 es un error (ADR-006).
- Proveedor preferente por producto (REST-010): la preferencia es de marca, no de proveedor (ADR-005).
- Trabajar sobre la rama local de PROTEUS sin comprobar que está al día con `main`: se editó una
  versión 10 commits por detrás. Comprobar `git status -sb` del repo de PROTEUS antes de escribir en él.
- Que el agente aplique cambios del contrato con `--permitir-cambios`: el control de permisos lo
  bloquea, y es correcto. El agente prepara la propuesta; la aplica el humano.
- Que el agente haga commit de `.claude/settings.json` (sus propios permisos y hooks): el control de
  permisos lo bloquea; lo revisa y commitea el humano.
- Comando `/capturas` para comparar con Figma: el usuario lo consideró innecesario.

- Fecha larga del Figma («Miércoles, 11 de noviembre de 2026») en la cabecera: contradice el paso 4 de
  `base-01` y el análisis; se sigue el contrato y se pregunta al equipo si se corrige la maqueta.
- Un `<img>` por cada variante de color de icono (activo/inactivo): descartado antes de implementar;
  habría que duplicar los 9 SVG. Se usa máscara CSS.
- Diálogo «Nuevo grupo» con stock mínimo, producto preferido y «necesita al menos un producto» (Figma
  `105:1199`): contradice CU-015 pasos 1-6 y el comentario de CU-011; se implementó solo el nombre y
  se pregunta al equipo.
- Nombre del grupo como enlace azul a la pantalla 11 en `cat-01`: esa pantalla llega con `cat-03`; un
  enlace que no lleva a ningún sitio engaña. Se muestra como texto.
- Marca como `<select>` del Figma en el diálogo de producto: no deja escribir una marca nueva, que
  exige CU-010 («Marca no registrada») y el paso 3 de `cat-02`. Se usa `<input list>`.
- Crear grupos desde el diálogo de producto (CU-010, «Grupo funcional inexistente»): contradice la
  precondición (≥ 1 grupo) y el paso 4 de `cat-02` (sin grupo = campo incorrecto).
- Exigir la URL con esquema (`https://`): el Figma de la ficha y de la edición la muestra sin esquema
  y el alta pone `https://` solo como ejemplo. Se acepta con o sin esquema.
- Mostrar en la ficha las tablas de pedidos y productos comprados con datos inventados: no existen
  pedidos hasta `ped-01`; se omiten.
- Exigir proveedor en la entrada sin pedido (CU-001, RQF-003): el Figma y RQI-006 no lo contemplan;
  el usuario decide que sea opcional.
- Resumen en vivo con JavaScript (se actualiza al escribir) en vez de un paso de resumen: el paso 5 de
  `ent-01` pide ver el resumen «antes de confirmar», y un paso servidor es comprobable sin navegador.
- Llamar «Fecha de recepción» a la fecha del diálogo: el usuario prefiere mantener «Fecha de entrega».
- `--dangerously-skip-permissions` para el modo autónomo: saltaría también las reglas «preguntar» y
  «denegar» del usuario. Se prefirió que el commit lo haga el script.
- Que el agente haga `git commit` en modo autónomo con `--allowedTools "Bash(git commit*)"`: probado en
  una carpeta temporal, la regla «preguntar» de `settings.json` gana y el comando se deniega.
- Script externo `scripts/autonomo.py` que lanzaba `claude -p` por funcionalidad (commit `998fb4a`):
  sustituido por el comando `/autonomo` por decisión del usuario. Seguía en el historial de git. Su
  hallazgo sigue valiendo: sin interfaz, las reglas «preguntar» de `settings.json` no se pueden contestar.
- Un botón «Guardar» en cada fila del Catálogo para el stock mínimo: el Figma no lo tiene; se guarda con
  Enter o al salir del campo.
- «Cancelar» como `type="reset"` en la pantalla del grupo: tras un error el campo lleva lo escrito y el
  reset lo dejaría ahí; es un enlace a la propia pantalla, que vuelve al valor guardado.
- Rechazar con 422 el motivo distinto de caducado cuando el envase ha caducado (el CU-004 dice que el caso de
  uso continúa tras advertir). E2E de la advertencia de caducado: imposible porque la entrada no admite lotes
  caducados; se cubre en integración (`test_env_02_paso3_*`).
- Caducado con `dias_restantes <= 0` (incluye el día del límite): contradice CU-006 («ya ha pasado») y CU-001.
- Tabla propia para los caducados: más grande; `Alerta` con `umbral = 0` basta (alert-02).
- Dos correos (próximas y caducadas por separado): más complejidad sin ganancia (alert-02).
- Unir caducidades y stock bajo en un solo correo: rompería el contrato de alert-01/02 (alert-03).
- Revisión al arrancar si pasó la hora de la revisión (alert-04): no pedido; provocaría correos inesperados en las demos.
- Persistir el último disparo del planificador (alert-04): añade tablas sin necesidad; `alertas_nuevas` ya resuelve el caso.
- Alertas de Inicio leídas de las tablas `alertas`/`alertas_stock` (inicio-01): dependen de que la revisión haya corrido y solo guardan lo ya avisado; se calculan en vivo desde el inventario.
- Columna datetime para la hora real del último envío (inicio-01): obliga a borrar la BD y tocar alert-01..03; se muestra la hora programada.
- Pasar los precios como parámetro sin catálogo (compra-01): la pantalla no tendría fuente de datos; se crea el catálogo.
- Sustituir la línea del grupo por el producto próximo (compra-01): REGN-012 trata las dos como entradas distintas.
- Usar el proveedor «Fresco Podología» en el E2E de compra-01: ensució la BD compartida y rompió `test_proveedores_e2e`; se usa «Podomed».
- Asignar cada producto a su proveedor más barato sin considerar mínimo ni portes (compra-02): incumple «intentando alcanzar el pedido mínimo» (CU-009 paso 5).
- Heurística voraz para el reparto (compra-02): menos fácil de justificar que la búsqueda exacta por subconjuntos, con pocos proveedores.
- Guardar la sugerencia en BD o en sesión de servidor (compra-03): el equipo solo la plantea si debe poder retomarse; el estado viaja en el formulario. `type="number"` en los envases: el navegador impediría probar el rechazo de no enteros.
- Vincular `Lote` a `Pedido` para contar los envases recibidos (ped-01): es diseño de ent-02; se usa `LineaPedido.envases_recibidos`, que ent-02 incrementará. Mostrar siempre 0 impediría distinguir Entregado de Cerrado incompleto.
- Calcular lo recibido por línea sumando los envases de los lotes (ent-02, ADR-007): `ped-01` ya lee la columna `envases_recibidos`; recalcularlo duplicaría la fuente de verdad.

## Historial
### 2026-11-27 · sesión 17 · ent-02 cerrada
[modo autónomo] Hecho: registro de la entrada de un pedido en uno o varios envíos (CU-001 con pedido; REGN-015, REGN-016): selector de pedido pendiente, líneas con pedidos, recibidos, pendientes y precio, lotes por línea con «Añadir otro lote» y «Quitar», confirmación solo si queda pendiente, «Cerrar como incompleto», y «Pedidos en los que aparece» en la ficha de producto. 23 tests nuevos (9 unitarios, 13 de integración, 1 E2E); `check` con 581 tests y `e2e` con 25 passed según el implementador. Descubierto: `Lote.linea_id` es columna nueva y obliga a borrar `var/madeja.db` y hacer `make seed`; `ent-02` era la última de `feature_list.json`; la captura no se comparó con Figma (3:309, solo `get_metadata`). Plan y decisiones: `docs/plans/auto/2026-11-27-ent-02.md`.
