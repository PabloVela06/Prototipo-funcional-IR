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
_Actualizado: 2026-11-26, cierre de la sesión 3 (`base-01` y `cat-01` cerradas)_

- **En curso:** nada a medias. 2/24 con `passes: true` (`base-01`, `cat-01`, ambas aprobadas por el
  `verificador`).
- **Estado del repo:** `check` en verde (46 tests: 3 de arquitectura, 20 de integración, 23 unitarios)
  y `e2e` en verde (4 tests). Solo `/` y `/catalogo` tienen pantalla real; las otras 7 rutas del menú
  son páginas marcador. Primer modelo persistente: `GrupoFuncional`.
- **Siguiente paso:** `/siguiente` para abrir `cat-02` (alta de producto, marcas y productos por marca:
  CU-010, CU-019, RQF-019). Figma: diálogos «Nuevo producto» `105:1160` y «Nueva marca» `105:1214`, y la
  sección «Marcas» de la pantalla 09 (`5:756`). Archivos: añadir `Producto` y `Marca` a
  `app/db/models.py`, reglas en `app/domain/productos.py` (nuevo), ampliar
  `app/web/routers/catalogo.py` y `templates/catalogo.html`. Al hacerlo, sustituir en
  `catalogo.py` (`_pagina`) el 0 productos / 0 unidades provisional por el recuento real (REGN-010).
- **Bloqueos:** ninguno.
- **Pendiente de aplicar:**
  1. Equipo: rehacer en PROTEUS las imágenes del diagrama de estados de pedido y del diagrama de
     clases (ADR-007). Detalle en `informes/2026-11-26-cambios-proteus-y-figma.md`.
  2. Usuario: guardar en PROTEUS y hacer commit y push del repo del equipo (OBJN-003, trazas de
     REGN-018, RQF-022 y RQNF-003, imágenes de las maquetas); `make doctor` avisa de cambios sin commit.
  3. Usuario: `git push` de los commits de `base-01` y `cat-01`.
- **Preguntas para el equipo:**
  1. Afecta a `inicio-01`: la maqueta de Inicio (`2:4`) muestra la fecha larga («Miércoles, 11 de
     noviembre de 2026») y el análisis exige `dd/mm/aaaa`. ¿Se corrige la maqueta?
  2. Afecta a todas las pantallas (la primera con contenido es `cat-02`): Inter no está cargada como
     fuente web y se usa la de sistema. ¿Se empaqueta Inter en `static/fonts/` para igualar el Figma?
  3. Afecta a `cat-01` (ya cerrada) y a la maqueta: el diálogo «Nuevo grupo» (`105:1199`) pide también
     stock mínimo y producto preferido y dice «Un grupo necesita al menos un producto», lo que
     contradice CU-015 (grupo sin productos). Se implementó solo el nombre. ¿Se corrige la maqueta?
  4. Afecta a `inv-01` y a las pantallas con etiquetas grises: el Figma no define ningún token gris
     de estado (solo ámbar, rojo y verde-punto). ¿Qué color usa «Sin existencias» / «Fuera de stock»?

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

## Historial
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
