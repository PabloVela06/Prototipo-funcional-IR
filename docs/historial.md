# Historial de sesiones (archivo)

Entradas antiguas de la sección «Historial» de `PROGRESS.md`, la más reciente primero.
Las mueve `scripts/archivar_historial.py` al cerrar cada funcionalidad: `PROGRESS.md`
conserva solo la última. No se carga al iniciar la sesión: consúltalo con Grep cuando
necesites saber por qué se hizo algo.

### 2026-11-27 · sesión 16 · ped-01 cerrada
[modo autónomo] Hecho: historial de pedidos (CU-013; REGN-015, REGN-017): agrupación por compra, estado derivado, líneas desplegables, filtros, ficha de proveedor con pedidos y último precio por envase, y acción «Registrar entrada» en los pendientes. 15 tests nuevos (5 unitarios, 10 de integración) y 1 E2E; `check` con 559 tests y `e2e` con 24 passed según el implementador. Descubierto: código y tests se escribieron casi a la vez (no se vio el rojo previo); no existía dato de recepción por pedido, así que se añadió `LineaPedido.envases_recibidos` (ent-02 lo usará); la captura no se comparó con Figma (solo `get_metadata`). Plan y decisiones: `docs/plans/auto/2026-11-27-ped-01.md`.

### 2026-11-27 · sesión 15 · compra-03 cerrada
[modo autónomo] Hecho: modificar y aceptar la compra sugerida (CU-014; REGN-008, REGN-015, REGN-017, REST-003): cambio de envases con recálculo de subtotales, importes y total; rechazo de cantidades no válidas manteniendo la anterior; mover línea a otro proveedor con precio o aviso; aceptar registra un pedido por proveedor con la misma fecha y precio congelado en una transacción; descartar o quitar todo no registra nada. 15 tests nuevos (5 unitarios, 10 de integración) y 1 E2E nuevo; `check` con 544 passed y `e2e` con 23 passed. Descubierto: los tests se escribieron después del código (no se vio el rojo previo); el nodo Figma 3:688 no se comparó, queda para revisión humana. Plan y decisiones: `docs/plans/auto/2026-11-27-compra-03.md`.

### 2026-11-27 · sesión 14 · compra-02 cerrada
[modo autónomo] Hecho: compra sugerida con datos del catálogo de proveedores (CU-009 pasos 3-6; RINT-004, REST-003, REGN-007, REGN-018, REGN-008): consulta por proveedor con URL, proveedor caído omitido con aviso, reparto exacto por subconjuntos (menor coste con portes, luego menos proveedores), bloques por proveedor con barra de pedido mínimo (ámbar/verde) y pie con total. 22 tests nuevos (13 unitarios, 9 de integración) y E2E ampliado; `check` con 529 passed y `e2e` con 22 passed. Descubierto: el nodo Figma 3:688 no se comparó; queda para revisión humana. Plan y decisiones: `docs/plans/auto/2026-11-27-compra-02.md`.

### 2026-11-27 · sesión 13 · compra-01 cerrada
[modo autónomo] Hecho: compra sugerida (CU-009 pasos 1, 2, 4, 6-8; REGN-006, REGN-012, REGN-018, REGN-008): pantalla `/compra-sugerida` con líneas de reposición y bloque «No disponibles», filtros `?grupo=` y `?producto=`, y catálogo de proveedores de prueba (ADR-006, `CatalogoPrueba`). 34 tests nuevos (unitarios, integración y 1 E2E); `check` con 507 passed y `e2e` con 22 passed. Descubierto: el dominio se escribió antes que sus tests unitarios; los de integración y E2E necesitaban router y plantilla. Plan y decisiones: `docs/plans/auto/2026-11-27-compra-01.md`.

### 2026-11-27 · sesión 12 · inicio-01 cerrada
[modo autónomo] Hecho: panel de Inicio (pantalla 01) con cuatro indicadores, lista de alertas con «Retirar envase» y «Sugerir compra», pedidos pendientes (vacío hasta que exista `Pedido`) y bloque «Avisos por correo» (CU-005, CU-006, CU-007, RQF-012, REGN-001/014). 18 tests nuevos (7 unitarios y 11 de integración) y 1 E2E; `check` en verde con 474 tests; `e2e` 21 passed. Descubierto: el indicador de pedidos vale 0 hasta el modelo `Pedido` (deuda anotada), y la hora del último envío es la programada (`ALERTAS_HORA`). Plan y decisiones: `docs/plans/auto/2026-11-27-inicio-01.md`.

### 2026-11-27 · sesión 11 · alert-04 cerrada
[modo autónomo] Hecho: la revisión diaria se ejecuta sola a `ALERTAS_HORA` con APScheduler (RQNF-004, REST-004),
arrancada y parada con la app; `PLANIFICADOR` la desactiva; un fallo no mata el planificador; la revisión manual
con `--fecha` queda cubierta por test (paso 3). 6 tests nuevos en `tests/integration/test_planificador.py`. `check`
en verde con 456 tests (informe del implementador). Descubierto: ninguna pregunta nueva para el equipo. Plan y
decisiones: `docs/plans/auto/2026-11-27-alert-04.md`.

### 2026-11-27 · sesión 10 · alert-03 cerrada
[modo autónomo] Hecho: revisión diaria con avisos de stock bajo por grupo funcional (CU-007, RQF-013, REGN-014):
tabla `alertas_stock`, correo propio con asunto distinto y cierre de alertas al reponerse; 16 tests nuevos. `check`
en verde con 450 tests (informe del implementador). Descubierto: ninguna pregunta nueva para el equipo; el alcance
de `inicio-01` y `compra-01` sobre estas alertas queda en las pistas. Plan y decisiones:
`docs/plans/auto/2026-11-27-alert-03.md`.

### 2026-11-27 · sesión 9 · cierre de sesión tras las tandas autónomas
- Hecho: dos tandas `/autonomo` sin intervención (`cat-04`, `cat-05`, `inv-01`, `inv-02` y `env-01`; y
  `env-02`, `cad-01`, `perfil-01`, `alert-01` y `alert-02`); medidas de ahorro de contexto y guía del harness
  al día (`98805b7`). 16/24 cerradas; `check` en verde con 434 tests.
- Descubierto: `alert-01` fue rechazada una vez por alcance indebido (planificador de `alert-04` y cambio de
  `make run`) y corregida. Al cerrar fallaron dos comprobaciones por detalles del implementador: un `print(`
  en `app/` y el id `alert-02` sin su literal con guion en los tests; ahora figuran en `implementador.md`.
  No hay remoto Git: `/autonomo N push` no podría subir (ver «Pendiente de aplicar» 3). `main` sigue en
  `cat-03`; el resto vive en `autonomo/2026-11-27-0023`.
- No verificado: el ahorro de tokens de las medidas (sin `/usage` antes y después); el push real; `e2e` no
  se ejecutó en el cierre de `alert-02` (sin interfaz).

### 2026-11-27 · sesión 8 · alert-02 cerrada
- [modo autónomo] Hecho: detección de envases caducados en la revisión diaria (CU-006, RQF-006, REGN-005; también
  REGN-004): envase en stock con límite anterior a hoy → alerta con umbral 0 persistida en `Alerta`, sin repetir;
  un único correo con `[CADUCADO]` y petición de retirada; el envase sigue en stock hasta su retirada; si el correo
  falla, reintento en la siguiente revisión. Código en `app/domain/alertas.py`. 8 tests nuevos (4 unit en
  `tests/unit/test_alertas.py`, 4 de integración en `tests/integration/test_revision_diaria.py`); 434 en total,
  `check` en verde. Sin UI: sin E2E ni captura. Descubierto: el día exacto del límite no se considera caducado
  (pregunta abierta 19). Detalle en `docs/plans/auto/2026-11-27-alert-02.md`.

### 2026-11-27 · sesión 7 · alert-01 cerrada
- [modo autónomo] Hecho: revisión diaria de avisos escalonados de caducidad (CU-005, RQF-012, RQNF-001; también
  REST-008, RINT-001, RQNF-004): alertas a 30, 15 y 3 días (3 con prioridad alta) sin repetir umbrales, un único
  correo al correo del perfil con las alertas nuevas y pendientes, reintento en la siguiente revisión si el correo
  falla, sin alertas para envases fuera de stock. Código en `app/domain/alertas.py`, `app/db/alertas.py`,
  `app/db/models.py` (`Alerta`), `app/integrations/email.py`, `app/jobs/revision_diaria.py`. 26 tests nuevos
  (`tests/unit/test_alertas.py`, `tests/integration/test_revision_diaria.py`); 426 en total, `check` en verde.
  Sin UI: no hay E2E ni captura. Descubierto: el panel de Inicio (`inicio-01`) aún no existe, así que las alertas
  pendientes solo son consultables con `db/alertas.py`; dos preguntas abiertas (ver «Preguntas para el equipo»).
  Detalle en `docs/plans/auto/2026-11-27-alert-01.md`.

### 2026-11-27 · sesión 6 · perfil-01 cerrada
- [modo autónomo] Hecho: pantalla 10 `/perfil` (RQF-012, REST-008, RINT-001, ACT-001): formulario con nombre,
  correo, teléfono, código postal y dirección, persistidos en la tabla `perfil` (fila única); el correo se valida
  con la regla de proveedores y, si no es válido, se rechaza y se marca el campo; recuadro con las alertas a
  30, 15 y 3 días y el día de la fecha límite. Código en `app/domain/perfil.py`, `app/db/perfil.py`,
  `app/web/routers/perfil.py`, `templates/perfil.html`. Captura en `var/capturas/perfil-01-perfil.png`.
  Descubierto: el recuadro no lleva el icono de correo del Figma; el envío de alertas al correo guardado queda
  para CU-005/006/007. Detalle en `docs/plans/auto/2026-11-27-perfil-01.md`.

### 2026-11-27 · sesión 5 · cad-01 cerrada
- [modo autónomo] Hecho: registro de control de caducidades, pantalla 05 `/caducidades` (CU-004 inicio, REGN-003,
  REGN-001, REGN-004, RQF-009): envases en stock ordenados por fecha límite de uso, pestañas «Caducados y próximos»,
  «Solo caducados» y «Todos en stock» con contadores, búsqueda por producto o lote, «Retirar» (diálogo CU-004 de la
  ficha) y «Ver ficha», y estilos de impresión. Código en `app/web/routers/caducidades.py`, `app/domain/inventario.py`
  (`VistaCaducidad`, `en_vista`), `app/db/stock.py` (`envases_en_stock`) y `templates/caducidades.html`. 12 tests
  nuevos; `check` (386) y `e2e` (19) en verde. Captura en `var/capturas/cad-01.png`. Plan:
  `docs/plans/auto/2026-11-27-cad-01.md`.
- Descubierto: el marcador de `/caducidades` estaba en `app/web/routers/marcadores.py` y ya no existe. Los
  lotes ya caducados no pueden darse de entrada (CU-001): los tests los insertan por BD. Preguntas nuevas 12 y 13
  en «Preguntas para el equipo». Diferencias con el Figma: la búsqueda va en la misma fila que las pestañas y el
  nombre del producto no amplía la marca; no hay captura de impresión en el Figma.

### 2026-11-27 · sesión 4 · env-02 cerrada
- [modo autónomo] Hecho: retirada de un envase desde la ficha (CU-004, REGN-004, REGN-005, REGN-010): botón
  «Retirar» por envase en stock, diálogo `105:1040` con motivo (agotado, caducado, deterioro) y fecha (hoy por
  defecto), aviso y propuesta de «caducado» si el límite ya pasó, cancelar sin escribir, y 409 si ya está fuera
  de stock. Validación en `app/domain/stock.py` (`validar_retirada`), acceso en `app/db/stock.py`
  (`registrar_retirada`), rutas en `app/web/routers/productos.py`. 23 tests nuevos; `check` (376) y `e2e` (18) en
  verde. Captura en `var/capturas/env-02-retirar.png`. Plan: `docs/plans/auto/2026-11-27-env-02.md`.
- Descubierto: no hay que cambiar el esquema (`Envase.fecha_retirada` ya existía desde `inv-02`). Cad-01 podrá
  reutilizar el diálogo.

### 2026-11-27 · sesión 3 · medidas de ahorro de contexto
- Hecho: hook de inicio recortado; `scripts/archivar_historial.py` (+ exigencia en `check_progress.py`) y
  `docs/historial.md`; `scripts/dividir_requisitos.py` y `docs/req/` (99 archivos, derivados);
  subagente `cerrador` (haiku) y cierre sin reanudar al implementador; `--quick` en el cierre del
  orquestador; Figma por `get_metadata` y frame `Contenido`; tests dirigidos en el implementador;
  `model: sonnet` en el verificador; `/siguiente`, `/handoff`, `docs/ui.md` y CLAUDE.md al día;
  `tests/unit/test_ahorro_contexto.py` (+ ampliado `test_harness.py`): 353 tests en verde.
- Medido: el hook inyectaba ~5.700 tokens de estado; toda su salida ronda ahora ~2.200 tokens;
  PROGRESS.md 43 KB → 27 KB;
  `docs/req/CU-011.md` 2,3 KB frente a los 67 KB de `docs/requisitos.md`. Corrección: el diagnóstico
  previo decía que el hook cargaba el Historial, pero cargaba «Decisiones vigentes» y «Descartado».
- No verificado: el ahorro real por funcionalidad en una tanda real; medir con `/usage` antes y después.
  El tipo `cerrador` puede no existir hasta recargar la sesión (el comando usa `general-purpose` con
  `model: haiku` y `cerrador.md` como alternativa).

### 2026-11-26 · sesión 3 · `/autonomo N push`
- Hecho: segundo argumento `push` en `.claude/commands/autonomo.md` (apartado 5: un único
  `git push -u origin autonomo/...` al final, con comprobaciones y sin `--force`), restricción 10 y
  sección «Modo autónomo» de CLAUDE.md, y un test de seguridad nuevo en `tests/unit/test_harness.py`
  (el único push permitido es el de la rama `autonomo/*`).
- No verificado: el push real. Con la regla `deny` actual de `settings.json` el orquestador no podrá
  ejecutarlo y lo informará; hay que aplicar el cambio de permisos de «Pendiente de aplicar» (0).

### 2026-11-26 · sesión 5 · `env-01` cerrada
- [modo autónomo] Hecho: apertura de un envase (CU-003, REGN-001, REGN-013): enlace «Abrir» por envase
  en stock y sin abrir, diálogo `105:1063` por `?abrir={id}`, `POST /productos/{id}/envases/{eid}/abrir`,
  `validar_apertura` en `app/domain/stock.py`, aviso con la nueva fecha límite. `check` (341) y `e2e` (17)
  en verde; `verificador` aprobó. Plan: `docs/plans/auto/2026-11-26-env-01.md`.
- Descubierto: `fecha_limite_uso` (inv-02) ya cubría los pasos 1-3. REGN-013 avisa pero no prohíbe: el
  botón del diálogo con aviso envía `confirmar=1`; un POST sin confirmar no abre. Los heredocs de la consola
  fallaron con comillas; se editó con las herramientas de archivo. Ver pregunta 11.

### 2026-11-26 · sesión 5 · `inv-02` cerrada
- [modo autónomo] Hecho: ficha de producto (CU-002 paso 4): datos, un bloque por lote y envases con estado,
  apertura, fecha límite (REGN-001) y retirada; miga «Inventario › grupo». `app/web/routers/productos.py`,
  `templates/producto.html`, `app/domain/inventario.py`. `check` (321) y `e2e` (16) en verde; `verificador`
  aprobó. Plan: `docs/plans/auto/2026-11-26-inv-02.md`.
- Descubierto: el modelo no tenía fecha de retirada; se añadió `Envase.fecha_retirada` (ver pregunta 10).
  Editar, Abrir, Retirar, pedidos y REGN-013 de la pantalla 03 quedan para otras funcionalidades.

### 2026-11-26 · sesión 4 · `inv-01` cerrada
- [modo autónomo] Hecho: pantalla Inventario (CU-002): grupos con existencias/mínimo y estado, productos con
  marca, «N uds (M env.)», próxima fecha límite y estado, «Preferido», temperatura y filtros por nombre,
  marca y estado. `app/domain/inventario.py`, `app/web/routers/inventario.py`, `templates/inventario.html`.
  `check` (310) y `e2e` (15) en verde; `verificador` aprobó los 6 pasos. Plan: `docs/plans/auto/2026-11-26-inv-01.md`.
- Descubierto: el Figma muestra estados por proximidad de caducidad y el paso solo dice «estado»; se
  aplicaron los umbrales de ADR-005. La ficha enlazada (`/productos/{id}`) aún no existe (`inv-02`).
### 2026-11-26 · sesión 3 · `cat-05` cerrada
- [modo autónomo] Hecho: renombrar, trasladar productos (añadir/quitar con destino) y eliminar grupos
  (CU-015, RQF-022, REGN-006): `app/domain/grupos.py`, `app/db/grupos.py`, `app/web/routers/grupos.py`,
  `templates/grupo.html`. Trasladar el preferido vacía la preferencia del origen. `check` (280) y `e2e`
  (14) en verde; `verificador` aprobó los 6 pasos. Plan: `docs/plans/auto/2026-11-26-cat-05.md`.
- Descubierto: los formularios con `form=` obligan a ajustar los tests de cat-03 que miraban los campos
  del formulario; las existencias se calculan por grupo, así que trasladar las «recalcula» sin más.
### 2026-11-26 · sesión 3 · `cat-04` cerrada
- [modo autónomo] Hecho: producto preferido de un grupo (CU-008, REGN-006): columna
  `producto_preferido_id`, `validar_preferido` en `app/domain/grupos.py`, `POST /grupos/{id}/preferido`,
  selector y etiqueta «Preferido» en `templates/grupo.html`, columna del Catálogo con «Producto · Marca».
  `check` (251 tests) y `e2e` (13) en verde; `verificador` aprobó los 4 pasos. Plan y decisiones sin
  confirmar en `docs/plans/auto/2026-11-26-cat-04.md`.
- **Borré `var/madeja.db`** (ADR-002, nueva columna en una tabla existente); `make seed` o arrancar la app
  la regenera. Cualquier BD local anterior queda inválida.
- Descubierto: `Producto.grupo` necesitó `foreign_keys=[grupo_id]` al haber dos FK entre las tablas.
  `campo_selector` marca ahora `selected` la opción vacía. Duda del botón extra: «Preguntas» 6.

### 2026-11-26 · sesión 3 · `cat-03` cerrada
- Hecho: stock mínimo y pantalla del grupo (CU-011, REGN-014): `app/domain/grupos.py`,
  `app/db/grupos.py`, `app/web/routers/grupos.py`, `app/web/textos.py`, `templates/grupo.html`, celda
  editable del Catálogo, `static/js/formularios.js`, barra de progreso y tokens de estado. `check` (233
  tests) y `e2e` (12) en verde; `verificador` aprobó los 6 pasos. Capturas comparadas a mano con
  `15:1147` y `5:756`: coinciden salvo la fecha límite y las acciones omitidas y la fuente.
- Descubierto: el Figma sí define el gris de estado (pregunta 4 cerrada) y corrige el punto de
  «Sin existencias» de `cat-01`. Los lectores de tabla de los tests de `cat-01` y `cat-02` pasaron a
  contar el valor del campo editable; sin cambiar ninguna aserción. Un script de edición mío falló por
  comillas en la consola antes de aplicar nada y se rehízo desde un archivo.
- No verificado por el `verificador`: la comparación visual con Figma (la hizo el agente principal).

### 2026-11-26 · sesión 3 · modo autónomo como comando de Claude
- Hecho: `.claude/commands/autonomo.md` (orquestador), `.claude/agents/implementador.md`
  (subagente con las reglas de decisión, fases A «implementar», B «cerrar» y corrección),
  `tests/unit/test_harness.py` (reglas de seguridad del comando y del agente) y la sección «Modo
  autónomo» de CLAUDE.md. Retirados `scripts/autonomo.py`, `siguiente-auto.md` y sus 25 tests.
- Descubierto: un lanzamiento real del script anterior (`autonomo.py 2`) se detuvo a petición del
  usuario tras leer `PROGRESS.md` en `cat-03`; no dejó cambios y se borró su rama vacía.
- No verificado: el comando `/autonomo` completo con un agente real. Los subagentes nuevos
  (`implementador`) pueden no aparecer hasta recargar la sesión; el comando usa `general-purpose` con
  `implementador.md` como alternativa. Los `git add`/`git commit` del orquestador piden permiso si tu
  `settings.json` los tiene en «preguntar», igual que con `/handoff`.

### 2026-11-26 · sesión 3 · modo autónomo (harness)
- Hecho: `scripts/autonomo.py` (orquestador), `.claude/commands/siguiente-auto.md` (reglas del agente),
  `tests/unit/test_autonomo.py` (25 tests con un entorno simulado: cola, rama, reintento, bloqueo,
  tiempo agotado, árbol sucio, `--dry-run`, y que el agente nunca recibe permisos de git) y la sección
  «Modo autónomo» de CLAUDE.md (restricción 1 con excepción). `check` (211 tests) en verde.
- Verificado: `--dry-run` y `--comprobar` (prueba real de `claude -p` con haiku en este repo: ejecuta
  `uv run`, sin permisos denegados, 0,035 USD).
- No verificado: una funcionalidad completa de principio a fin con el agente real. La primera tanda
  real es la prueba; se recomienda `autonomo.py 1`.
- Descubierto: el modo sin interfaz no puede contestar las reglas «preguntar» (ver «Descartado»);
  una carpeta sin confianza ignora las reglas `allow` de su `settings.json`.

### 2026-11-26 · sesión 3 · `ent-01` cerrada
- Hecho: entrada sin pedido (CU-001, REGN-009, REGN-010, REGN-011): `app/domain/stock.py`,
  `app/domain/valores.py`, `app/db/stock.py`, `Lote` y `Envase` en `app/db/models.py`,
  `app/web/routers/entradas.py`, `templates/entradas.html` y estilos de resumen y notas. El Catálogo
  usa las existencias reales. Plan en `docs/plans/2026-11-26-lotes-y-envases.md` (cerrado).
  `check` (186 tests) y `e2e` (10) en verde; `verificador` aprobó los 6 pasos. Capturas comparadas a
  mano con `105:1014` y `3:309`: coinciden salvo el selector de proveedor añadido, el botón
  «Continuar», el paso de resumen y la fuente.
- Descubierto: al reformatear, el hook de formato cambia las firmas y rompe los scripts de edición por
  texto exacto (un ajuste mío se abortó sin aplicar nada: se releyó el archivo antes de repetirlo).
  El `verificador` señaló que «Descartar lote» dependía del texto del error; ahora se compara con la
  constante `CADUCADO`. Diálogo de entrada: Figma sin proveedor ni resumen (ver «Preguntas» 6).
- No verificado por el `verificador`: la comparación visual con Figma (la hizo el agente principal).

### 2026-11-26 · sesión 3 · `prov-01` cerrada
- Hecho: proveedores (CU-012, CU-018, RQF-014, REST-003): `app/domain/proveedores.py`,
  `app/domain/errores.py`, `app/db/proveedores.py`, `Proveedor` en `app/db/models.py`,
  `app/web/routers/proveedores.py`, `templates/proveedores.html`, estilos de lista y ficha en
  `static/css/componentes.css` y el filtro `url_corta`. `check` (119 tests) y `e2e` (8) en verde;
  `verificador` aprobó los 7 pasos. Capturas comparadas a mano con `4:806`, `105:1249` y `105:1284`:
  coinciden salvo las tablas omitidas, la URL del diálogo de edición y la fuente.
- Descubierto: con `aria-labelledby` y `aria-label` a la vez en la ficha, la región tomaba el nombre del
  proveedor y no «Ficha del proveedor» (lo detectó el E2E); se dejó solo `aria-label`. mypy estricto no
  admite reexportar `DatosIncorrectos` desde `productos.py`: se importa de `errores.py`.
- No verificado por el `verificador`: la comparación visual con Figma (la hizo el agente principal).

### 2026-11-26 · sesión 3 · `cat-02` cerrada
- Hecho: marcas (CU-019), alta de producto (CU-010, RQF-021) y productos por marca (RQF-019):
  `app/domain/productos.py`, `app/db/productos.py`, `Marca` y `Producto` en `app/db/models.py`,
  rutas en `app/web/routers/catalogo.py`, `templates/catalogo.html`, `templates/components/campo.html`
  y estilos en `static/css/componentes.css`. `check` (79 tests) y `e2e` (6) en verde; `verificador`
  aprobó los 8 pasos. Capturas comparadas a mano con `105:1160`, `105:1214` y `5:756`: coinciden salvo
  la flecha nativa del selector, el botón añadido y la fuente.
- Descubierto: el Figma no encaja con CU-010 en el diálogo (marca como selector) ni en la pantalla 09
  (sin botón «Nuevo producto»); ver «Preguntas para el equipo» 5. La tabla de diálogos del análisis
  dice que «Nuevo grupo» pide stock mínimo, otra discrepancia con CU-015 (pregunta 3).
- Corrección: el recuento de tests del cierre de `cat-01` («20 de integración, 23 unitarios») estaba
  mal repartido; el total (46) era correcto.
- No verificado por el `verificador`: la comparación visual con Figma (la hizo el agente principal).
  Las existencias siguen en 0 provisional hasta `ent-01`.

### 2026-11-26 · sesión 3 · `cat-01` cerrada
- Hecho: grupos funcionales (CU-015, RQF-022, REGN-014): `app/domain/grupos.py`, `app/db/models.py`,
  `app/db/grupos.py`, `app/web/routers/catalogo.py`, `templates/catalogo.html`, diálogo «Nuevo grupo»,
  `static/css/componentes.css`, `static/js/dialogos.js`. `check` (46 tests) y `e2e` (4) en verde;
  `verificador` aprobó los 4 pasos. Capturas del Catálogo y del diálogo comparadas a mano con `5:756`
  y `105:1199`: coinciden salvo la fuente (Inter no se carga).
- Descubierto: el Figma trae en el diálogo campos que CU-015 no admite y ningún token gris de estado
  (ver «Preguntas para el equipo» 3 y 4). `python-multipart` ya estaba en las dependencias.
- No verificado por el `verificador`: la comparación visual con Figma (la hizo el agente principal).
  Productos y existencias del Catálogo son 0 provisionales hasta `cat-02`.

### 2026-11-26 · sesión 3 · `base-01` cerrada
- Hecho: menú lateral, cabecera, formatos y páginas marcador (`app/web/`, `templates/components/`,
  `static/css/layout.css`, `static/icons/`). Tests escritos en rojo antes del código; `check` (23) y
  `e2e` (2) en verde; `verificador` aprobó los 5 pasos. Captura de Inicio comparada a mano con `1:79`
  y `2:4`: coincide salvo la tipografía (Inter no se carga).
- Hecho: `/siguiente` exige ahora una columna «qué comprobará» por test en el plan.
- Descubierto: el hook de formato lanza avisos intermedios al encadenar ediciones (los de imports que
  se añaden en un segundo Edit); desaparecen al terminar. El test E2E medía el `<nav>` (207 px) y no el
  `<aside>` (240 px); corregido.
- No verificado por el `verificador`: la comparación visual con Figma (la hizo el agente principal) ni
  la ausencia de reglas de negocio en plantillas (solo patrones prohibidos).

### 2026-11-26 · sesión 2 (cierre final) · documentación del harness
- Hecho: apuntes de Google Docs ampliados con las seis herramientas nuevas en su subsistema (Capa de
  Instrucciones, Capa de Ejecución y nueva Capa de Retroalimentación y Verificación), verificado
  releyendo el documento.
- Hecho: `informes/guia-crear-harness.md`, guía reutilizable para montar harness en otros proyectos
  (sin nada específico de este dominio ni de PROTEUS).
- Hecho: el hook PostToolUse solo actúa sobre `.py` del proyecto (antes se ejecutaba sobre archivos
  temporales de fuera). Probado dentro y fuera del proyecto.

### 2026-11-26 · sesión 2 (cierre) · herramientas nuevas del harness
- Hecho: `tests/unit/test_arquitectura.py`, `scripts/check_trazabilidad.py`, deriva de PROTEUS en
  `doctor`, `.githooks/pre-commit` (activado por `make setup`), hook PostToolUse
  `.claude/hooks/format-on-edit.sh` y comando `/siguiente` (regla en CLAUDE.md).
- Verificado provocando cada fallo: 3/3 restricciones detectadas, cita a un código inexistente, `.db`
  en el commit, error de lint devuelto al agente (exit 2). `make check` en verde.
- Pendiente del usuario: revisar y hacer commit de `.claude/settings.json` (registra el hook
  PostToolUse y prohíbe al agente `git commit --no-verify`); el control de permisos no deja al agente
  hacer commit de sus propios permisos.

### 2026-11-26 · sesión 2 (cierre) · auditoría del harness
- Descubierto: el cierre anterior rompió PROGRESS.md (buscó «## Estado actual» y encontró ese texto
  dentro del comentario de cabecera): el hook dejó de inyectar el estado. Corregido.
- Descubierto: la caché de navegadores de Playwright desapareció y `make e2e` fallaba; `doctor` no lo
  detectaba. Reinstalado; `doctor` ahora lo comprueba.
- Hecho: `scripts/check_progress.py` en `make check` (probado provocando el fallo); `make seed`
  informa en vez de fallar hasta `ent-01`; `docs/plans/README.md` (la carpeta no estaba en git);
  `deny` para `check_feature_list.py --permitir-cambios`.
- Verificado: `make check`, `make e2e` (1 passed), `doctor`, hooks de inicio, guardián del contrato,
  paridad `Makefile`/`tasks.py`/`CLAUDE.md`.

### 2026-11-26 · sesión 2 (cierre, ampliación) · imágenes de pantallas
- Hecho: OBJN-003 con marca preferente; exportador sin secciones duplicadas; `docs/` regenerado.
- Hecho: Figma, pantalla 06 con columna «Quitar» (CU-014) y etiqueta «Sustituye al preferido»
  (REGN-006, REGN-018); pantalla 07 con un pedido «Recibido parcialmente» (3 de 5) y otro «Cerrado
  incompleto» (REGN-015, ADR-007) y filas «Compra del…» de altura normal.
- Hecho: imágenes de las maquetas MOCK-001…011 sustituidas en `assets/` del proyecto PROTEUS (ZIP del
  usuario y exportación de 06 y 07). Los `pantalla_0X_*.svg` sin uso se dejan (decisión del usuario).
- Pendiente del usuario: guardar en PROTEUS, reabrir el proyecto y hacer commit y push en el repo del equipo.

### 2026-11-26 · sesión 2 (cierre)
- Hecho: propuesta de contrato legible (`docs/propuestas/contrato-2026-11-26.md`) y regla en
  `CLAUDE.md`. El usuario la aplicó (`78a597a`: alert-01, ent-02, ped-01). PROTEUS guardado y subido por el usuario (`f2157c8`). `make check` en verde.
- Descubierto: comprobar si un cambio está aplicado mirando `git diff` falla si ya está en un commit;
  hay que mirar `git log` o el contenido. Pasó con la propuesta de contrato.
- Descubierto: el control de permisos también bloquea ejecutar el script del contrato sobre una copia;
  la propuesta se escribió a mano a partir del script.

### 2026-11-26 · sesión 2 (tarde) · fusión de PROTEUS
- Descubierto: PROTEUS tenía abierta la rama `LRH6979` del 20/11, 10 commits por detrás de `main`. El
  usuario fusionó `main` resolviendo conflictos (su versión gana donde ambos tocaron). El equipo
  renumeró restricciones (REST-006→007, 007→008, 008→009, 009→010) y añadió RQG-001…005, RQI-001…006 y MOCK-001…011.
- Hecho: reaplicado lo que la fusión revirtió y resueltas las contradicciones nuevas con decisiones del
  usuario: REST-009 solo temperatura, REST-010 marca preferente, RQG-003/SUBS-003 30/15/3/0, stock
  mínimo por grupo (RQI-002, RQI-007 y RQI-008 nuevos), recepción en varios envíos (ADR-007), CU-006,
  RQF-004, RQF-019, RQF-022 nuevo, REGN-015 sin pago. Contraseña (RQI-001) se mantiene en PROTEUS y
  queda fuera del MVP. Exportador con requisitos generales. Figma: pantallas 01, 04, 07 y 10.

### 2026-11-26 · sesión 2 · revisión del harness
- Hecho: hooks de inicio verificados en una sesión nueva con otro modelo.
- Hecho: `PROGRESS.md` reestructurado (reglas de escritura en comentario, bloqueos separados de
  preguntas, estado sin inventario).
- Hecho: el usuario resolvió las 4 preguntas abiertas y las 6 inconsistencias (ADR-005 aceptada,
  ADR-006 nueva). Aplicado en PROTEUS: umbrales 30/15/3/0 (RQNF-001, REST-007, RQF-012, RINT-001,
  pantallas 01 y 10), solo el umbral más próximo (CU-005), REST-003/008/009 reescritas, pedido mínimo
  fuera del registro de proveedores (RQF-014, CU-012, pantalla 08, diálogos), CU-018 y CU-019 nuevos,
  183 citas antiguas en 36 artefactos sustituidas por códigos actuales. `docs/` regenerado.
  Contrato actualizado (prov-01, cat-02, compra-01/02, alert-01/02/04, perfil-01, inicio-01).
  Figma: pedido mínimo quitado de la pantalla 08 (lista, ficha y nota) y de los componentes de
  diálogo Nuevo/Editar proveedor (`105:1249`, `105:1284`); notas reescritas según REST-003.
- Hecho: REGN-018 «Producto no disponible para la compra» creada en PROTEUS; REGN-006 matizada
  (preferido solo si está disponible); CU-009 paso 4 con excepciones «Producto no disponible para la
  compra» y «Nada disponible para comprar»; CU-014 y pantalla 06 sin precios ni portes editables.
  Contrato `compra-01/02/03` actualizado por el usuario según REGN-018. Figma, pantalla 06 (`3:688`):
  precio por envase y gastos de envío pasan a texto no editable, «Mover esta línea» usa el precio de
  la web y se añade el bloque «No disponibles para la compra» (`2028:1403`).
- Descubierto: en la app de escritorio, la salida de los hooks no se ve en una sesión que continúa
  otra; en una sesión nueva sí llega.

### 2026-11-25/26 · sesión 1 · construcción del harness
- Hecho: repo git, uv (Python 3.12), esqueleto FastAPI, Makefile + `scripts/tasks.py`, setup, doctor,
  permisos, hooks, `/handoff`, verificador, CI, `CLAUDE.md`, `docs/` exportadas de PROTEUS,
  ADR-001…005. Harness probado de punta a punta (setup ×2, test roto hace fallar `check`, guardián
  del contrato, aviso de cierre incompleto, E2E con Chromium).
- Hecho: `feature_list.json` revisado con el usuario: 9 correcciones, 23 → 24 funcionalidades (7b54ef6).
- Descubierto: en Windows no hay `make` ni `jq`. Los textos de PROTEUS citan reglas con numeración
  antigua (RN-xx); tabla de equivalencias en `docs/requisitos.md`.
