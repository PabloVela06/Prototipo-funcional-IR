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
_Actualizado: 2026-11-26, cierre de `env-01` en modo autónomo (`base-01`, `cat-01`..`cat-05`, `prov-01`, `ent-01`, `inv-01`, `inv-02` y `env-01` cerradas)_

- **En curso:** nada a medias. 11/24 con `passes: true` (`base-01`, `cat-01`, `cat-02`, `prov-01`,
  `ent-01`, `cat-03`, `cat-04`, `cat-05`, `inv-01`, `inv-02`, `env-01`, todas aprobadas por el `verificador`).
- **Estado del repo:** `check` en verde (341 tests) y `e2e` en verde (17 tests). Pantallas reales: `/`
  (solo la cabecera), `/inventario`, `/productos/{id}` (ficha con «Abrir» envase; sin editar, retirar ni pedidos),
  `/catalogo`, `/grupos/{id}`, `/proveedores` y `/entradas/nueva` (solo «Entrada sin pedido»); las otras 4
  rutas del menú son páginas marcador. Modelos: `GrupoFuncional` (con `producto_preferido_id`), `Marca`,
  `Producto`, `Proveedor`, `Lote` y `Envase` (con `fecha_apertura`, `motivo_retirada` y `fecha_retirada`).
- **Siguiente paso:** `/autonomo 1` (o `/siguiente`) para abrir `env-02` (retirada de un envase, CU-004,
  REGN-004, REGN-005, REGN-010): añade la acción «Retirar» junto a «Abrir» en `templates/producto.html`
  y un POST en `app/web/routers/productos.py` (mismo patrón: `?retirar={envase_id}` abre el diálogo
  `105:...` de `docs/ui.md`); validación en `app/domain/stock.py` (junto a `validar_apertura`) y acceso
  a datos en `app/db/stock.py`; rellena `Envase.fecha_retirada`, `motivo_retirada` y `estado`.
- **Bloqueos:** ninguno.
- **Pendiente de aplicar:**
  0. Usuario, para que `/autonomo N push` pueda subir sin preguntar: en `.claude/settings.json`, quitar
     `Bash(git push*)` de `deny` y añadir `Bash(git push -u origin autonomo/*)` a `allow` (el resto de
     pushes seguirán pidiendo permiso). La regla `deny` gana siempre y no la toca el agente.
  0. Usuario: `Envase.fecha_retirada` (nueva en `inv-02`) obliga a borrar `var/madeja.db` si es anterior
     (ADR-002, sin migraciones); luego `make seed`.
  1. Equipo: rehacer en PROTEUS las imágenes del diagrama de estados de pedido y del diagrama de
     clases (ADR-007). Detalle en `informes/2026-11-26-cambios-proteus-y-figma.md`.
  2. Usuario: guardar en PROTEUS y hacer commit y push del repo del equipo (OBJN-003, trazas de
     REGN-018, RQF-022 y RQNF-003, imágenes de las maquetas); `make doctor` avisa de cambios sin commit.
  3. Usuario: `git push` de los commits de `base-01`, `cat-01`, `cat-02`, `prov-01`, `ent-01`, el modo
     autónomo y `cat-03`.
  4. `ent-02` añadirá `Lote.linea_pedido_id` a una tabla existente: obligará a borrar `var/madeja.db`
     (ADR-002, sin migraciones). Si tienes una `var/madeja.db` anterior a `cat-04`, bórrala ya.
  5. Modo autónomo: no se ha probado `/autonomo` con un agente real; empezar por `/autonomo 1`.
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

## Decisiones vigentes
- Stack Python monolítico, renderizado en servidor (ADR-001).
- SQLite sin migraciones mientras no haya datos reales (ADR-002).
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

## Descartado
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

## Historial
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
