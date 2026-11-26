# Cambios en PROTEUS y Figma · 26/11/2026

Informe para el equipo IR_G2-12. Resume los cambios hechos en la especificación (PROTEUS) y en el
diseño (Figma) al preparar el prototipo funcional, las decisiones que los motivan y lo que queda
pendiente de vuestra parte.

- **Proyecto PROTEUS:** repositorio `gis-ir/IR2627-G2-12`, rama `LRH6979`, fusionada con `main` del 22/11.
- **Figma:** «Clínica Velázquez · Control de caducidades · Iteración 1 (Copia)».
- Todas las decisiones las tomó Pablo; el detalle está en `docs/decisiones/` del repositorio del prototipo.

---

## 1. Pendiente para vosotros

| # | Qué | Dónde | Motivo |
|---|---|---|---|
| 1 | Rehacer la imagen del **diagrama de estados de pedido**: añadir *Recibido parcialmente* (pendiente con parte recibida) y *Cerrado incompleto* (tiene fecha de entrega pero no llegó todo). Transiciones: PendienteDeRecibir → RecibidoParcialmente (llega un envío incompleto) → Recibido (llega lo que falta) o → CerradoIncompleto (el podólogo lo cierra). | `assets/stm_Pedido.svg` (figura «Diagrama de estado de pedido») | Un pedido puede llegar en varios envíos (REGN-015). El texto «Explicación del diagrama de pedido» ya está actualizado; la imagen no. |
| 2 | Rehacer la imagen del **diagrama de clases**: en `Lote`, atributo `-Date fechaRecepcion`; en `LineaPedido`, operaciones `+getEnvasesRecibidos() int` y `+getEnvasesPendientes() int`. | `assets/Modelado conceptual-diagrama de clases.drawio.svg` | Mismo motivo. La «Descripción de las clases del sistema» ya lo incluye. |

Los archivos `pantalla_0X_*.svg` de `assets/` ya no los usa ningún objeto; se dejan tal cual.

---

## 2. Decisiones de contenido

| Tema | Decisión | Antes |
|---|---|---|
| Avisos de caducidad | **30, 15, 3 y 0 días** antes de la fecha límite de uso (0 = caducado). Si se saltan varios umbrales (equipo apagado), solo se avisa del más próximo. | «Un mes, 15 días y al límite» en unos sitios y «30, 15 y 3» en otros. |
| Datos de proveedores | Precio, disponibilidad, pedido mínimo y gastos de envío **no se introducen a mano**: se leen de la web del proveedor (en el producto final, un agente de IA; en el prototipo, datos de prueba). El proveedor solo guarda nombre, correo, teléfono y URL. | REST-003 decía que se introducían a mano; RQF-014 y la pantalla 08 pedían el pedido mínimo. |
| Producto sin precio | **Nueva regla REGN-018**: un producto sin precio en ningún proveedor es «no disponible para la compra»; nunca se le pone un precio a mano. Si era el preferido, se propone el más económico disponible del grupo, avisando. | CU-009 pedía al podólogo que indicara proveedor y precio. |
| Preferencia | Solo **marca preferente** (a través del producto preferido de cada grupo). No hay proveedor preferente. | REST-010 y OBJN-003 hablaban de proveedor preferente. |
| Conservación | Solo **temperatura máxima** (opcional). No hay restricción genérica ni distinción de termolábiles. | REST-009, OBJN-005 y SUBS-001 pedían una restricción genérica. |
| Stock mínimo | Por **grupo funcional**, no por producto. | RQI-002 lo guardaba por producto. |
| Recepción de pedidos | Un pedido puede llegar en **varios envíos**; sigue pendiente hasta completarse o hasta que el podólogo lo **cierra como incompleto**. Cada lote guarda su fecha de recepción. | Quedaba abierto en CU-001. |
| Contraseña (RQI-001) | Se mantiene en PROTEUS para el producto final; el prototipo no tiene inicio de sesión. | — |
| Códigos | Todas las citas usan los códigos actuales (REGN, RQF, RQNF, RINT, OBJN). | Había citas con la numeración antigua (RN-xx, RF-xx…). |

---

## 3. Cambios en PROTEUS, por artefacto

### Nuevos
- **REGN-018** · Producto no disponible para la compra (traza a OBJN-003).
- **RQF-022** · Gestión de grupos funcionales (trazas a OBJN-002 y OBJN-003).
- **RQI-007** · Información de los grupos funcionales. **RQI-008** · Información de las marcas.
- **CU-018** · Modificar un proveedor (diálogo «Editar proveedor»).
- **CU-019** · Registrar una marca (diálogo «Nueva marca»).
- En **CU-001**: excepción «Cerrar el pedido como incompleto».
- En **CU-009**: excepciones «Producto no disponible para la compra» (sustituye a «Producto sin precio») y «Nada disponible para comprar».

### Modificados
- **Objetivos y subsistemas:** OBJN-003 (marca preferente), OBJN-005 y SUBS-001 (solo temperatura), SUBS-003 (30/15/3/0; se quitó «alertas por restricción de temperatura» y la cita «PRC-02» pasa a PRON-002).
- **Requisitos generales y de información:** RQG-003 (30/15/3/0), RQI-002 (sin stock mínimo), RQI-004 (envases recibidos, fecha de entrega), RQI-006 (fecha de recepción del lote).
- **Requisitos funcionales:** RQF-004 (al abrir solo se registra la fecha), RQF-012 (30/15/3/0), RQF-014 (sin pedido mínimo), RQF-019 (productos de la marca).
- **Reglas de negocio:** REGN-006 (preferido solo si está disponible), REGN-015 (varios envíos, sin «y paga»).
- **No funcionales y restricciones:** RQNF-001 y RQNF-002, REST-003, REST-008, REST-009 y REST-010; RINT-001.
- **Casos de uso:** CU-001 (pasos 3, 4, 7, 8 y excepción «Envío incompleto»), CU-005 paso 3 (solo el umbral más próximo), CU-006 (caducado es un dato calculado), CU-009 (paso 4 y comentario), CU-012 (sin pedido mínimo), CU-014 (excepción «Proveedor sin precio» cita REGN-018), CU-015 (comentario remite a RQF-022).
- **Análisis:** descripción de clases (Pedido, LineaPedido, Lote), explicación del diagrama de pedido, pantallas 01, 04, 06, 07, 08 y 10 y tabla de diálogos.
- **Trazas añadidas:** REGN-018 → OBJN-003; RQF-022 → OBJN-002 y OBJN-003; RQNF-003 → OBJN-004 (esta última faltaba en vuestra versión).
- **Citas:** 183 referencias con numeración antigua en 36 artefactos sustituidas por los códigos actuales.

### Imágenes de las maquetas (MOCK-001…011)
Sustituidas en `assets/` por la exportación actual de Figma. Cambian de contenido 01, 04, 06, 07, 08 y 10.

---

## 4. Cambios en Figma

| Pantalla | Cambio |
|---|---|
| 01 Inicio y 10 Perfil | Texto de avisos: 30, 15 y 3 días y el día en que se alcanza la fecha límite. |
| 04 Registrar entrada | «Fecha de recepción del envío» y botón secundario «Cerrar como incompleto». |
| 06 Compra sugerida | Precio por envase y gastos de envío pasan a ser **no editables**; «Mover esta línea» usa el precio de la web; columna «Quitar»; etiqueta «Sustituye al preferido»; bloque «No disponibles para la compra». |
| 07 Pedidos | Ejemplos «Recibido parcialmente» (3 de 5) y «Cerrado incompleto»; nota sobre envíos múltiples; filas «Compra del…» con altura normal. |
| 08 Proveedores | Sin pedido mínimo en la lista ni en la ficha; nota al pie actualizada. |
| Diálogos Nuevo/Editar proveedor | Sin campo «Pedido mínimo (€)»; nota explicando que esos datos salen de la web. |

Los productos del bloque «No disponibles para la compra» de la pantalla 06 (gasa estéril y vendaje tubular) son datos de ejemplo.
