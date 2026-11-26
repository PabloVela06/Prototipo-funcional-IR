<!--
Cómo escribir en este archivo (apuntes de Harness Engineering):
- Hechos, no narrativa: "el COUNT tarda 300 ms", no "estuve mirando el rendimiento".
- Concreto: rutas de archivo, comandos, cifras, ids de funcionalidad, códigos de PROTEUS.
- Honesto con la verificación: "tests escritos; no pasan: X", nunca "casi terminado".
- Sin duplicar el diff: el qué está en git; aquí, el porqué y lo que queda.
Reglas: "Estado actual" se reescribe entero en cada cierre (/handoff). Nunca se borran entradas de
"Decisiones vigentes" ni de "Descartado". El historial va de la más reciente a la más antigua, una
entrada por sesión. Los hooks dependen de los títulos "## Estado actual
_Actualizado: 2026-11-26, cierre de la sesión 2 (harness, PROTEUS fusionado y alineado)_

- **En curso:** nada a medias. Ninguna funcionalidad iniciada (0/24 con `passes: true`).
- **Estado del repo:** esqueleto FastAPI con reloj inyectable; `make check` en verde (2 tests,
  contrato 0/24). `docs/` exportado de la versión fusionada de PROTEUS (rama `LRH6979` del repo del
  equipo, commit `f2157c8`, ya subido). Harness completo; hooks verificados en una sesión nueva.
- **Siguiente paso:** el usuario revisa `docs/propuestas/contrato-2026-11-26.md` y, si la aprueba,
  ejecuta `uv run python var/contrato_fusion.py` y
  `uv run python scripts/check_feature_list.py --permitir-cambios` y hace un commit propio. Después,
  en una sesión nueva: prueba de arranque en frío (qué es el sistema, cómo se ejecuta, cómo se
  verifica) y empezar `base-01`: menú lateral y cabecera desde los nodos de Figma `1:682` y `2:4`
  (`docs/ui.md`), en `templates/base.html` y `templates/components/`.
- **Bloqueos:** ninguno. (La propuesta de contrato solo afecta a `alert-01`, `ent-02` y `ped-01`, que
  van después de `base-01`.)
- **Pendiente de aplicar:**
  1. Contrato: propuesta en `docs/propuestas/contrato-2026-11-26.md` (script `var/contrato_fusion.py`,
     no versionado). Motivo: renumeración REST-007→REST-008 (`alert-01`) y varios envíos (ADR-007).
  2. Equipo: actualizar la imagen del diagrama de estados de pedido en PROTEUS (ADR-007).
  3. Figma: revisar las filas «Compra del…» de la pantalla 07, que se ven demasiado altas (ya estaban así).
- **Preguntas para el equipo:** ninguna abierta.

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
- Un pedido puede recibirse en varios envíos; queda pendiente hasta completarse o cerrarse como
  incompleto (ADR-007). Motivo: decisión del usuario sobre la duda abierta de CU-001.
- Solo temperatura máxima (REST-009), marca preferente sin proveedor preferente (REST-010) y stock
  mínimo por grupo funcional (RQI-002/RQI-007), reaplicados tras la fusión. Motivo: decisiones del usuario.
- Contraseña del usuario (RQI-001): se mantiene en PROTEUS para el producto final; fuera del MVP (ADR-004).
- Las propuestas de cambio del contrato se escriben en `docs/propuestas/` con antes → después. Motivo:
  el usuario no podía revisar la propuesta en el código de un script.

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

## Historial
### 2026-11-26 · sesión 2 (cierre)
- Hecho: propuesta de contrato legible (`docs/propuestas/contrato-2026-11-26.md`) y regla en
  `CLAUDE.md`. PROTEUS guardado y subido por el usuario (`f2157c8`). `make check` en verde.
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
