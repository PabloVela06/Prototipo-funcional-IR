# Requisitos del MVP (instantánea de PROTEUS)

> Generado por `scripts/exportar_proteus.py` el 25/11/2026 desde el ERS de
> MADEJA IR. **No editar a mano**: cambiar en PROTEUS y volver a exportar.
> Los IDs (CU-xxx, REGN-xxx…) son los de PROTEUS; citarlos en tests y commits.

## Equivalencia de códigos

Los textos (sobre todo el Documento de Análisis y las dependencias de los CU) citan las
reglas con una numeración antigua **RN-xx** y los requisitos como **RF-xx**. En código,
tests y commits se usan **siempre los códigos de PROTEUS** (REGN-0xx, RQF-0xx).

| Antiguo | PROTEUS | | Antiguo | PROTEUS |
|---|---|---|---|---|
| RN-01 | REGN-001 Fecha límite de uso | | RN-11 | REGN-010 Existencias en unidades |
| RN-02 | REGN-002 Caducidad por envase | | RN-12 | REGN-011 Trazabilidad por lote |
| RN-03 | REGN-003 Registro de control | | RN-13 | REGN-012 Compra sugerida |
| RN-04 | REGN-004 Estado de los envases | | RN-14 | REGN-013 Envase abierto |
| RN-05 | REGN-005 Prohibición de uso | | RN-15 | REGN-014 Stock mínimo por grupo |
| RN-07 | REGN-006 Producto preferido | | RN-16 | REGN-015 Registro de pedidos |
| RN-08 | REGN-007 Pedido mínimo | | RN-17 | REGN-016 Coherencia lote-línea |
| RN-09 | REGN-008 Sugerencia no vinculante | | RN-18 | REGN-017 Agrupación de pedidos |
| RN-10 | REGN-009 Registro por QR | | RF-nn | RQF-0nn |

(Deducida comparando los textos; RN-06 no aparece. Algunas citas internas de los propios
REGN usan otra numeración: ante la duda, manda el contenido de la regla.)

## Alcance

Fuera del MVP (ver `docs/decisiones/ADR-004-alcance.md`): CU-016, CU-017, RINT-002, RINT-003, RINT-004, RQF-002.

## Objetivos de negocio

- **OBJN-001 · Maximizar el control de la vida útil**: Realizar un seguimiento de la fecha límite de uso de los medicamentos, el material fungible y el instrumental reutilizable (incluida la caducidad de la esterilización), y del periodo de validez tras la apertura de los envases multidosis. Así el registro de control de caducidad estará siempre disponible ante una inspección sanitaria de la CS, y se aprovechará al máximo la vida útil de los productos y se reducirán las retiradas.
- **OBJN-002 · Optimizar la gestión de stock e inventario**: Mantener un registro automatizado de las existencias de cada producto en almacén y gabinete, con sus entradas y salidas, y establecer alertas de umbral mínimo para evitar la rotura de stock de productos clave, en especial los de baja rotación.
- **OBJN-003 · Optimizar el proceso de compra**: Reducir el tiempo que el Podólogo dedica a revisar el inventario y los pedidos anteriores, mediante un algoritmo que sugiera pedidos que alcancen el pedido mínimo de cada proveedor y eviten gastos de envío. La sugerencia tendrá en cuenta el proveedor preferente de ciertos productos y la comparación de precios entre proveedores, para ahorrar tiempo y dinero.
- **OBJN-004 · Minimizar la carga administrativa del profesional**: Centralizar y automatizar las tareas de gestión de inventario y pedidos que hoy hace el Podólogo/Administrador a mano, para maximizar sus horas de atención al paciente, aumentar la rentabilidad y reducir su desgaste diario.
- **OBJN-005 · Maximizar la integridad y seguridad de los materiales**: Facilitar el registro de la temperatura máxima de conservación de ciertos productos y advertir sobre los productos termolábiles que requieren cadena de frío, para preservar su eficacia clínica, evitar pérdidas económicas por deterioro y cumplir la normativa sanitaria.

## Actores del sistema

- **ACT-001 · Podólogo**: Usuario único del sistema (Rafael Velázquez). Da de alta, modifica y elimina productos, registra proveedores, organiza los grupos funcionales, registra entradas, aperturas y retiradas, consulta el inventario, establece sus preferencias y su stock mínimo, y revisa y acepta las compras sugeridas.
- **ACT-002 · Tiempo**: Representa la revisión periódica y automática del inventario que el sistema realiza sin intervención del usuario (RNF.02, REST-004).

## Casos de uso

### CU-001 · Registrar la entrada de un pedido

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo reciba en la clínica un pedido realizado a un proveedor.

**Rendimiento:** Paso 7: menos de 2 segundos.

**Frecuencia:** De 2 a 4 veces al mes.

**Realizaciones simultáneas:** 1

**Fuentes:** Entrevista con Rafael Velázquez (27/09/2026) y entrevista de seguimiento.

**Dependencias:** OBJ-01, OBJ-02, RF-02, RF-03, RF-10, RN.02, RN-10, RN-11, RN-12, RN-16, RN-17, RI-02

**Precondición:** Existe al menos un pedido sin fecha de entrega (pendiente de recibir).

**Secuencia normal:**

1. **Podólogo** solicita al sistema registrar la entrada de un pedido.
   - *Excepción «Cancelación»*: si en cualquier paso, el actor Podólogo cancela la operación:
     - **El sistema** no registra nada.
     - …y termina.
2. **El sistema** muestra los pedidos pendientes de recibir.
   - *Excepción «Sin pedidos pendientes»*: si no hay pedidos pendientes o la entrada no procede de un pedido:
     - **Podólogo** selecciona el producto y el proveedor.
     - …y continúa el caso de uso.
3. **Podólogo** selecciona el pedido recibido e indica su fecha de entrega.
4. **El sistema** muestra las líneas del pedido con su producto y el número de envases pedidos.
5. **Podólogo** proporciona, para cada línea, uno o varios lotes con su número, su fecha de caducidad y el número de envases recibidos.
   - *Excepción «Lectura del código QR»*: si el actor Podólogo escanea el código QR de un envase:
     - **El sistema** extrae del código QR el número de lote, la fecha de caducidad y la cantidad.
     - …y continúa el caso de uso.
   - *Excepción «Código QR ilegible»*: si el código QR no puede leerse:
     - **El sistema** informa de que no puede leer el código QR y solicita los datos manualmente.
     - …y continúa el caso de uso.
   - *Excepción «Lote caducado»*: si la fecha de caducidad de un lote es anterior a la fecha actual:
     - **El sistema** avisa de que el lote está caducado.
     - **Podólogo** corrige la fecha de caducidad o descarta el lote.
     - …y continúa el caso de uso.
6. **Podólogo** confirma la recepción.
   - *Excepción «Cantidad distinta a la pedida»*: si el número de envases recibidos de una línea no coincide con el pedido:
     - **El sistema** muestra la diferencia y solicita confirmación.
     - …y continúa el caso de uso.
7. **El sistema** registra cada lote asociado al producto de su línea, crea sus envases en estado «en stock», registra la fecha de entrega del pedido y actualiza las existencias.
8. **El sistema** informa de que la entrada se ha registrado correctamente.

**Postcondición:** Los lotes y envases recibidos están registrados en stock, el pedido tiene fecha de entrega y las existencias de los productos están actualizadas.

*Importancia: critical · Urgencia: high*

> Comentario del equipo: El código QR es una vía opcional (RN-10). Falta confirmar con Rafael si un mismo pedido puede llegar en varios envíos.

### CU-002 · Consultar el inventario

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera conocer el estado de sus productos, sus existencias y sus caducidades, o mostrar el registro de control de caducidad en una inspección.

**Rendimiento:** Pasos 2 y 4: menos de 1 segundo.

**Frecuencia:** Varias veces al día.

**Realizaciones simultáneas:** 1

**Fuentes:** Entrevista con Rafael Velázquez (27/09/2026) y entrevista de seguimiento.

**Dependencias:** OBJ-01, OBJ-02, RF-08, RF-09, RF-21, RN.03, RNF.07

**Precondición:** Ninguna.

**Secuencia normal:**

1. **Podólogo** solicita al sistema consultar el inventario.
   - *Excepción «Registro de control de caducidad»*: si el actor Podólogo solicita el registro de control de caducidad:
     - **El sistema** muestra los envases en stock ordenados de la fecha límite de uso más próxima a la más lejana.
     - …y continúa el caso de uso.
2. **El sistema** muestra los productos agrupados por grupo funcional, con su marca, sus existencias, su próxima fecha límite de uso y su estado.
   - *Excepción «Sin productos registrados»*: si no hay ningún producto registrado:
     - **El sistema** informa de que no hay ningún producto registrado.
     - …y termina.
3. **Podólogo** selecciona un producto.
4. **El sistema** muestra la información del producto: marca, grupo funcional, unidades por envase, existencias, periodo de validez tras la apertura, temperatura máxima de conservación, sus lotes y envases con su fecha límite de uso y su estado, y los pedidos en los que aparece.

**Postcondición:** El sistema no modifica ninguna información.

*Importancia: critical · Urgencia: high*

> Comentario del equipo: Incluye el listado de próximas caducidades (RF-09), que es el registro exigible en una inspección (RN.03).

### CU-003 · Registrar la apertura de un envase

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo abra un envase multidosis.

**Rendimiento:** Paso 4: menos de 1 segundo.

**Frecuencia:** Varias veces a la semana.

**Realizaciones simultáneas:** 1

**Fuentes:** Entrevista con Rafael Velázquez (27/09/2026) y entrevista de seguimiento.

**Dependencias:** OBJ-01, RF-04, RF-05, RN.01, RN-14

**Precondición:** El producto tiene al menos un envase en stock sin fecha de apertura.

**Secuencia normal:**

1. **Podólogo** solicita al sistema registrar la apertura de un envase de un producto.
2. **El sistema** muestra los envases en stock sin abrir de ese producto, con su lote y su fecha de caducidad.
3. **Podólogo** selecciona el envase e indica la fecha de apertura, que por defecto es la fecha actual.
   - *Excepción «Fecha de apertura futura»*: si la fecha de apertura es posterior a la fecha actual:
     - **El sistema** solicita corregir la fecha de apertura.
     - …y continúa el caso de uso.
   - *Excepción «Otro envase abierto»*: si ya hay otro envase abierto del mismo producto:
     - **El sistema** advierte de que ya hay otro envase abierto y solicita confirmación.
     - …y continúa el caso de uso.
4. **El sistema** registra la fecha de apertura y recalcula la fecha límite de uso como la más próxima entre la fecha de caducidad del lote y la fecha de apertura más el periodo de validez tras la apertura.
   - *Excepción «Producto sin periodo de validez»*: si el producto no tiene periodo de validez tras la apertura:
     - **El sistema** mantiene como fecha límite de uso la fecha de caducidad del lote.
     - …y continúa el caso de uso.
5. **El sistema** muestra la nueva fecha límite de uso del envase.

**Postcondición:** El envase tiene fecha de apertura y su fecha límite de uso está actualizada.

*Importancia: critical · Urgencia: high*

> Comentario del equipo: RF-04 habla de registrar el periodo de validez al abrir, pero el modelo conceptual lo guarda en el producto, por lo que aquí solo se registra la fecha de apertura.

### CU-004 · Registrar la retirada de un envase

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo agote un envase o lo retire por caducado o deteriorado.

**Rendimiento:** Paso 6: menos de 1 segundo.

**Frecuencia:** Varias veces a la semana.

**Realizaciones simultáneas:** 1

**Fuentes:** Entrevista con Rafael Velázquez (27/09/2026) y entrevista de seguimiento.

**Dependencias:** OBJ-01, OBJ-02, RF-07, RF-10, RN.04, RN-05, RN-11

**Precondición:** El producto tiene al menos un envase en stock.

**Secuencia normal:**

1. **Podólogo** solicita al sistema retirar un envase de un producto.
2. **El sistema** muestra los envases en stock de ese producto, con su lote y su fecha límite de uso.
3. **Podólogo** selecciona el envase y el motivo de la retirada: agotado, caducado o deterioro.
   - *Excepción «Motivo distinto de caducado»*: si el envase ha superado su fecha límite de uso y el motivo elegido no es «caducado»:
     - **El sistema** advierte de que el envase ha caducado y propone «caducado» como motivo.
     - …y continúa el caso de uso.
4. **El sistema** solicita confirmación.
5. **Podólogo** confirma la retirada.
   - *Excepción «Retirada sin confirmar»*: si el actor Podólogo no confirma:
     - **El sistema** no registra nada.
     - …y termina.
6. **El sistema** cambia el estado del envase a «fuera de stock», registra la fecha y el motivo de la retirada y resta sus unidades de las existencias del producto.
7. **El sistema** informa de que la retirada se ha registrado correctamente.

**Postcondición:** El envase está fuera de stock con su fecha y motivo de retirada, y las existencias del producto están actualizadas.

*Importancia: critical · Urgencia: high*

> Comentario del equipo: El consumo completo es una retirada con motivo «agotado» (RN.04), y el mismo caso de uso cubre la retirada de envases caducados o deteriorados.

### CU-005 · Avisar de la proximidad de caducidad

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando llegue la hora programada de la revisión diaria del inventario.

**Rendimiento:** La revisión completa termina en menos de 1 minuto.

**Frecuencia:** Una vez al día.

**Realizaciones simultáneas:** 1

**Fuentes:** Entrevista con Rafael Velázquez (27/09/2026) y entrevista de seguimiento.

**Dependencias:** OBJ-01, RF-05, RF-12, RF-18, RN.01, RNF.02, RNF.06, RI-01, REST-007

**Precondición:** El usuario tiene un correo electrónico registrado.

**Secuencia normal:**

1. **Tiempo** inicia la revisión diaria del inventario.
2. **El sistema** calcula la fecha límite de uso de cada envase en stock.
3. **El sistema** selecciona los envases que han alcanzado un umbral de 30, 15 o 3 días hasta su fecha límite de uso y de cuyo umbral todavía no ha avisado.
   - *Excepción «Sin umbrales nuevos»*: si ningún envase ha alcanzado un umbral nuevo:
     - **El sistema** no envía ningún correo.
     - …y termina.
4. **El sistema** genera, por cada envase seleccionado, una alerta con el producto, el lote, la fecha límite de uso y los días restantes. Las alertas del umbral de 3 días tienen prioridad alta.
5. **El sistema** envía al actor Podólogo un correo electrónico con las alertas generadas.
   - *Excepción «Fallo del correo»*: si el correo no puede enviarse:
     - **El sistema** mantiene las alertas en el panel y reintenta el envío en la siguiente revisión.
     - …y continúa el caso de uso.
6. **El sistema** muestra las alertas en el panel de inicio, cada una con la opción de generar una compra sugerida (CU-009).

**Postcondición:** Las alertas están registradas, enviadas por correo y visibles en el panel de inicio.

*Importancia: critical · Urgencia: high*

> Comentario del equipo: Quien inicia el caso de uso es el sistema por tiempo, no el podólogo. El paso 3 dice «ha alcanzado un umbral» y no «faltan exactamente 30 días», para que un aviso no se pierda si el equipo estuvo apagado (RNF.06).

### CU-006 · Detectar envases caducados

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando llegue la hora programada de la revisión diaria del inventario.

**Rendimiento:** La revisión completa termina en menos de 1 minuto.

**Frecuencia:** Una vez al día.

**Realizaciones simultáneas:** 1

**Fuentes:** Entrevista con Rafael Velázquez (27/09/2026) y entrevista de seguimiento.

**Dependencias:** OBJ-01, RF-06, RN.04, RN-05, RNF.02, RI-01

**Precondición:** El usuario tiene un correo electrónico registrado.

**Secuencia normal:**

1. **Tiempo** inicia la revisión diaria del inventario.
2. **El sistema** selecciona los envases en stock cuya fecha límite de uso ya ha pasado.
   - *Excepción «Sin envases caducados»*: si no hay ningún envase caducado:
     - **El sistema** no envía ningún correo.
     - …y termina.
3. **El sistema** marca cada envase seleccionado como caducado.
4. **El sistema** envía al actor Podólogo un correo electrónico con los envases caducados para que los retire.
   - *Excepción «Fallo del correo»*: si el correo no puede enviarse:
     - **El sistema** mantiene el aviso en el panel y reintenta el envío en la siguiente revisión.
     - …y continúa el caso de uso.
5. **El sistema** muestra los envases caducados en el panel de inicio, cada uno con la opción de retirarlo (CU-004).

**Postcondición:** Los envases caducados están marcados como tales y el podólogo ha sido avisado. Siguen en stock hasta que el podólogo registre su retirada.

*Importancia: critical · Urgencia: high*

> Comentario del equipo: La caducidad se controla por envase (RN.02), no por producto. El sistema no retira el envase por sí mismo, porque la retirada física la hace el podólogo.

### CU-007 · Avisar de stock bajo

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando llegue la hora programada de la revisión diaria del inventario.

**Rendimiento:** La revisión completa termina en menos de 1 minuto.

**Frecuencia:** Una vez al día.

**Realizaciones simultáneas:** 1

**Fuentes:** Entrevista con Rafael Velázquez (27/09/2026) y entrevista de seguimiento.

**Dependencias:** OBJ-02, RF-11, RF-13, RF-18, RN-15, RNF.02, RI-01

**Precondición:** El usuario tiene un correo electrónico registrado y al menos un grupo funcional tiene stock mínimo.

**Secuencia normal:**

1. **Tiempo** inicia la revisión diaria del inventario.
2. **El sistema** calcula, para cada grupo funcional, la suma de las existencias de sus productos.
3. **El sistema** selecciona los grupos funcionales cuya suma está por debajo de su stock mínimo y de los que todavía no ha avisado desde que bajaron.
   - *Excepción «Sin stock bajo nuevo»*: si ningún grupo funcional tiene stock bajo nuevo:
     - **El sistema** no envía ningún correo.
     - …y termina.
4. **El sistema** genera, por cada grupo seleccionado, una alerta con el grupo funcional, sus existencias y su stock mínimo.
5. **El sistema** envía al actor Podólogo un correo electrónico con las alertas generadas.
   - *Excepción «Fallo del correo»*: si el correo no puede enviarse:
     - **El sistema** mantiene las alertas en el panel y reintenta el envío en la siguiente revisión.
     - …y continúa el caso de uso.
6. **El sistema** muestra las alertas en el panel de inicio, cada una con la opción de generar una compra sugerida (CU-009).

**Postcondición:** Las alertas de stock bajo están registradas, enviadas por correo y visibles en el panel de inicio.

*Importancia: critical · Urgencia: high*

> Comentario del equipo: El stock mínimo es del grupo funcional, no del producto (RN-15). El podólogo lo establece en CU-011 (RF-11).

### CU-008 · Establecer el producto preferido de un grupo funcional

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera indicar qué producto, y por tanto qué marca, prefiere para un grupo funcional.

**Rendimiento:** Paso 6: menos de 1 segundo.

**Frecuencia:** Ocasional (al configurar el sistema o al cambiar de marca).

**Realizaciones simultáneas:** 1

**Fuentes:** Entrevista con Rafael Velázquez (27/09/2026) y entrevista de seguimiento.

**Dependencias:** OBJ-03, RF-15, RN-07

**Precondición:** Existe al menos un grupo funcional con productos.

**Secuencia normal:**

1. **Podólogo** solicita al sistema establecer las preferencias de un grupo funcional.
2. **El sistema** muestra los grupos funcionales.
3. **Podólogo** selecciona un grupo funcional.
4. **El sistema** muestra los productos del grupo con su marca y sus existencias, indicando cuál es el producto preferido actual.
5. **Podólogo** selecciona el producto preferido o indica que no tiene preferencia.
   - *Excepción «Cancelación»*: si el actor Podólogo cancela la operación:
     - **El sistema** no modifica nada.
     - …y termina.
6. **El sistema** registra la preferencia, que se aplicará en las siguientes compras sugeridas.
7. **El sistema** informa de que la preferencia se ha guardado correctamente.

**Postcondición:** El grupo funcional tiene registrado su producto preferido, o ninguno.

*Importancia: high · Urgencia: low*

> Comentario del equipo: Rafael confirmó que su preferencia es de marca y no de proveedor; como cada producto pertenece a una marca, elegir el producto preferido fija también la marca. Solo puede elegirse un producto del propio grupo (RN-07).

### CU-009 · Generar una compra sugerida

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera reponer los productos con stock bajo o con envases próximos a caducar.

**Rendimiento:** Pasos 2, 4, 5 y 6: menos de 5 segundos. Paso 3: depende de las páginas de los proveedores; el sistema las consulta a la vez y espera como máximo 15 segundos por página.

**Frecuencia:** De 2 a 4 veces al mes.

**Realizaciones simultáneas:** 1

**Fuentes:** Entrevista con Rafael Velázquez (27/09/2026) y entrevista de seguimiento.

**Dependencias:** OBJ-03, OBJ-04, RF-14, RF-16, RF-18, RN-07, RN-08, RN-09, RN-13, RNF 05, RI-05, REST-002

**Precondición:** Hay al menos un proveedor registrado con la URL de su página web.

**Secuencia normal:**

1. **Podólogo** solicita al sistema una compra sugerida.
   - *Excepción «Inicio desde una alerta»*: si el caso de uso se inicia desde una alerta (CU-005 o CU-007):
     - **El sistema** parte de los productos de esa alerta.
     - …y continúa el caso de uso.
2. **El sistema** selecciona los grupos funcionales con stock bajo y los productos con envases de caducidad próxima.
   - *Excepción «Nada que reponer»*: si ningún grupo funcional tiene stock bajo y ningún envase está próximo a caducar:
     - **El sistema** informa de que no hay nada que reponer.
     - …y termina.
3. **El sistema** consulta la página web de cada proveedor registrado, a partir de su URL, para obtener el precio actual de los productos seleccionados.
   - *Excepción «Página de proveedor no disponible»*: si la página de un proveedor no responde o no puede leerse:
     - **El sistema** indica que no puede leer la página del proveedor y continúa sin sus precios.
     - …y continúa el caso de uso.
   - *Excepción «Producto no disponible en un proveedor»*: si un producto no aparece en la página de un proveedor o no se encuentra su precio:
     - **El sistema** considera el producto no disponible en ese proveedor.
     - …y continúa el caso de uso.
4. **El sistema** elige para cada grupo funcional su producto preferido o, si no lo tiene, el más económico según los precios obtenidos.
   - *Excepción «Producto sin precio»*: si un producto no tiene precio en ningún proveedor:
     - **El sistema** muestra el producto sin proveedor asignado y solicita al podólogo que elija un proveedor e indique el precio.
     - …y continúa el caso de uso.
5. **El sistema** reparte los productos entre los proveedores buscando el menor precio total y el menor número de proveedores, e intentando alcanzar el pedido mínimo de cada uno.
6. **El sistema** muestra un pedido por proveedor con sus líneas (producto, número de envases y precio unitario), su importe, sus gastos de envío y su importe total.
   - *Excepción «Pedido mínimo no alcanzado»*: si un pedido no alcanza el pedido mínimo de su proveedor:
     - **El sistema** indica el importe que falta y el coste de los gastos de envío.
     - …y continúa el caso de uso.
7. **El sistema** Revisar, modificar y aceptar la compra sugerida

**Postcondición:** La compra sugerida está mostrada y el podólogo puede revisarla y aceptarla (CU-014). No se ha registrado ningún pedido.

*Importancia: critical · Urgencia: medium*

> Comentario del equipo: Sustituye a «Cliente solicita el diseño de un pedido personalizado». El sistema nunca compra por sí mismo (RN-09, REST-002). Los precios no se guardan por proveedor: el sistema los lee de la página web de cada proveedor, a partir de la URL registrada en CU-012, cada vez que genera una sugerencia (RI-05), y solo los conserva en las líneas del pedido que se registra en CU-014. REST-003 dice que los precios se introducen a mano y habría que corregirla. Queda por decidir cómo se obtienen los gastos de envío de cada proveedor y si sus páginas permiten leer los precios de forma automática. La revisión, la modificación y la aceptación de la sugerencia se describen en CU-014.

### CU-010 · Dar de alta un producto

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera registrar un producto nuevo que va a empezar a controlar.

**Rendimiento:** Paso 6: menos de 1 segundo.

**Frecuencia:** Muchas veces al empezar a usar el sistema y de forma ocasional después.

**Realizaciones simultáneas:** 1

**Fuentes:** Requisitos del apartado 6.3 y entrevista con Rafael Velázquez (27/09/2026).

**Dependencias:** OBJ-01, OBJ-02, RF-01, RF-04, RF-21, RN-11, CU-015

**Precondición:** Existe al menos un grupo funcional.

**Secuencia normal:**

1. **Podólogo** solicita al sistema dar de alta un producto.
   - *Excepción «Cancelación»*: si en cualquier paso, el actor Podólogo cancela la operación:
     - **El sistema** no registra nada.
     - …y termina.
2. **El sistema** solicita el nombre, la marca, el grupo funcional, las unidades por envase, el periodo de validez tras la apertura y la temperatura máxima de conservación.
3. **Podólogo** proporciona los datos del producto.
   - *Excepción «Marca no registrada»*: si la marca del producto no está registrada:
     - **Podólogo** indica el nombre de la marca.
     - **El sistema** registra la marca.
     - …y continúa el caso de uso.
   - *Excepción «Grupo funcional inexistente»*: si no existe el grupo funcional adecuado:
     - **El sistema** Crear el grupo funcional
     - …y continúa el caso de uso.
4. **El sistema** comprueba que los datos obligatorios están completos y son válidos, y que no existe otro producto con el mismo nombre y la misma marca.
   - *Excepción «Datos incorrectos»*: si falta algún dato obligatorio o las unidades por envase no son un número entero mayor que cero:
     - **El sistema** indica los campos incorrectos.
     - …y continúa el caso de uso.
   - *Excepción «Producto duplicado»*: si ya existe un producto con el mismo nombre y la misma marca:
     - **El sistema** informa de que ya existe ese producto.
     - …y termina.
5. **Podólogo** confirma el alta.
6. **El sistema** registra el producto en su grupo funcional, sin existencias y sin ser el producto preferido del grupo.
7. **El sistema** informa de que el producto se ha registrado correctamente.

**Postcondición:** El producto está registrado en su grupo funcional, sin existencias, y puede recibir entradas (CU-001) y aparecer en las compras sugeridas (CU-009).

*Importancia: critical · Urgencia: high*

> Comentario del equipo: Sin este caso de uso no puede registrarse ninguna entrada (CU-001). El nombre, la marca, el grupo funcional y las unidades por envase son obligatorios; el periodo de validez tras la apertura (RF-04) y la temperatura máxima (RF-21) son opcionales, porque no todos los productos los tienen (RN.01).

### CU-011 · Establecer el stock mínimo de un grupo funcional

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera indicar cuántas unidades como mínimo quiere tener de un grupo funcional antes de ser avisado de que se está quedando sin existencias.

**Rendimiento:** Paso 6: menos de 1 segundo.

**Frecuencia:** Ocasional (al configurar cada grupo y al ajustar el consumo).

**Realizaciones simultáneas:** 1

**Fuentes:** Requisitos del apartado 6.3 y entrevista con Rafael Velázquez (27/09/2026).

**Dependencias:** OBJ-02, RF-11, RF-13, RN-11, RN-15

**Precondición:** Existe al menos un grupo funcional.

**Secuencia normal:**

1. **Podólogo** solicita al sistema establecer el stock mínimo de un grupo funcional.
   - *Excepción «Cancelación»*: si en cualquier paso, el actor Podólogo cancela la operación:
     - **El sistema** no modifica nada.
     - …y termina.
2. **El sistema** muestra los grupos funcionales con sus existencias actuales, en unidades, y su stock mínimo actual.
3. **Podólogo** selecciona un grupo funcional.
4. **El sistema** solicita el nuevo stock mínimo, en unidades.
5. **Podólogo** indica la cantidad.
   - *Excepción «Cantidad no válida»*: si la cantidad no es un número entero mayor o igual que cero:
     - **El sistema** indica que la cantidad no es válida.
     - …y continúa el caso de uso.
   - *Excepción «Stock mínimo cero»*: si el actor Podólogo indica cero:
     - **El sistema** no avisará de stock bajo de ese grupo.
     - …y continúa el caso de uso.
6. **El sistema** registra el stock mínimo del grupo funcional.
   - *Excepción «Existencias por debajo del mínimo»*: si las existencias actuales del grupo ya están por debajo del nuevo mínimo:
     - **El sistema** advierte en pantalla de que las existencias están por debajo del mínimo; el aviso por correo lo envía en la siguiente revisión diaria (CU-007).
     - …y continúa el caso de uso.
7. **El sistema** informa de que el stock mínimo se ha guardado correctamente.

**Postcondición:** El grupo funcional tiene registrado su stock mínimo, que la próxima revisión diaria utilizará para detectar el stock bajo (CU-007).

*Importancia: critical · Urgencia: medium*

> Comentario del equipo: CU-007 no puede avisar de stock bajo mientras el grupo no tenga stock mínimo. La cantidad se expresa en unidades sueltas y no en envases (RN-11). También podría pedirse al crear un grupo (CU-015); se mantiene aparte porque es la configuración que activa CU-007.

### CU-012 · Registrar un proveedor

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera dar de alta un proveedor al que compra o piensa comprar.

**Rendimiento:** Paso 6: menos de 1 segundo.

**Frecuencia:** Ocasional.

**Realizaciones simultáneas:** 1

**Fuentes:** Requisitos del apartado 6.3 y entrevista con Rafael Velázquez (27/09/2026).

**Dependencias:** OBJ-04, RF-14, RN-08

**Precondición:** Ninguna.

**Secuencia normal:**

1. **Podólogo** solicita al sistema registrar un proveedor.
   - *Excepción «Cancelación»*: si en cualquier paso, el actor Podólogo cancela la operación:
     - **El sistema** no registra nada.
     - …y termina.
2. **El sistema** solicita el nombre, el correo, el teléfono, la URL y el importe de pedido mínimo para no pagar gastos de envío.
3. **Podólogo** proporciona los datos del proveedor.
   - *Excepción «Datos opcionales sin indicar»*: si el actor Podólogo no indica el correo, el teléfono, el importe de pedido mínimo o la URL:
     - **El sistema** deja en blanco el correo o el teléfono, considera que el proveedor no tiene mínimo si no se indica el importe y, si falta la URL, avisa de que no podrá incluirse en las compras sugeridas (CU-009).
     - …y continúa el caso de uso.
4. **El sistema** comprueba que los datos son válidos y que no existe otro proveedor con el mismo nombre.
   - *Excepción «Datos incorrectos»*: si falta el nombre o el correo o la URL no tienen un formato válido:
     - **El sistema** indica los campos incorrectos.
     - …y continúa el caso de uso.
   - *Excepción «Proveedor duplicado»*: si ya existe un proveedor con el mismo nombre:
     - **El sistema** informa de que ya existe ese proveedor.
     - …y termina.
5. **Podólogo** confirma el alta.
6. **El sistema** registra el proveedor.
7. **El sistema** informa de que el proveedor se ha registrado correctamente.

**Postcondición:** El proveedor está registrado y puede utilizarse al recibir pedidos (CU-001) y en las compras sugeridas (CU-009).

*Importancia: critical · Urgencia: medium*

> Comentario del equipo: CU-009 necesita al menos un proveedor registrado con URL, porque lee los precios de su página web (RI-05). El precio de los productos no se registra aquí ni se guarda por proveedor. RF-14 tampoco incluye los gastos de envío de cada proveedor, que CU-009 necesita calcular. Ningún requisito cubre modificar o eliminar un proveedor.

### CU-013 · Consultar el historial de pedidos

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera revisar qué ha comprado, a qué proveedor y cuándo, o saber qué pedidos están pendientes de recibir.

**Rendimiento:** Pasos 2 y 4: menos de 1 segundo.

**Frecuencia:** Varias veces al mes.

**Realizaciones simultáneas:** 1

**Fuentes:** Requisitos del apartado 6.3 y entrevista con Rafael Velázquez (27/09/2026).

**Dependencias:** OBJ-04, RF-20, RN-16, RN-18

**Precondición:** Ninguna.

**Secuencia normal:**

1. **Podólogo** solicita al sistema consultar el historial de pedidos.
2. **El sistema** muestra las compras, de la más reciente a la más antigua, con su fecha de realización, sus proveedores, su importe total y su estado (pendiente de recibir o recibida).
   - *Excepción «Sin pedidos registrados»*: si no hay ningún pedido registrado:
     - **El sistema** informa de que no hay ningún pedido registrado.
     - …y termina.
   - *Excepción «Filtro de compras»*: si el actor Podólogo filtra por proveedor, por fechas o por pedidos pendientes:
     - **El sistema** muestra solo las compras que cumplen el filtro.
     - …y continúa el caso de uso.
3. **Podólogo** selecciona una compra.
4. **El sistema** muestra los pedidos de la compra. De cada pedido muestra su proveedor, sus líneas con el producto, el número de envases y el precio unitario, su importe, sus gastos de envío, su importe total y su fecha de entrega.
   - *Excepción «Pedido pendiente de recibir»*: si un pedido está pendiente de recibir:
     - **El sistema** Registrar la entrada del pedido
     - …y continúa el caso de uso.

**Postcondición:** El sistema no modifica ninguna información.

*Importancia: high · Urgencia: low*

> Comentario del equipo: Cubre el historial centralizado de RF-20. Una compra es el conjunto de pedidos con la misma fecha de realización (RN-18); el modelo conceptual no tiene una clase Compra, por lo que el sistema la obtiene agrupando pedidos. Desde aquí no se modifican ni se borran pedidos, porque su precio queda congelado al registrarlos (RN-16).

### CU-014 · Aceptar o modificar una compra sugerida

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera ajustar la compra que le ha sugerido el sistema y aceptarla para dejar registrados sus pedidos.

**Rendimiento:** Paso 3: menos de 1 segundo. Paso 5: menos de 2 segundos.

**Frecuencia:** De 2 a 4 veces al mes.

**Realizaciones simultáneas:** 1

**Fuentes:** Requisitos del apartado 6.3 y entrevista con Rafael Velázquez (27/09/2026).

**Dependencias:** OBJ-03, OBJ-04, RF-16, RF-17, RN-08, RN-09, RN-16, RN-18, REST-002, CU-009

**Precondición:** El sistema ha mostrado una compra sugerida (CU-009).

**Secuencia normal:**

1. **Podólogo** revisa la compra sugerida: un pedido por proveedor con sus líneas, su importe, sus gastos de envío y su importe total.
2. **Podólogo** modifica, si lo desea, las cantidades, añade o quita líneas o las cambia de proveedor.
   - *Excepción «Cantidad no válida»*: si el actor Podólogo indica una cantidad que no es un número entero mayor que cero:
     - **El sistema** indica que la cantidad no es válida y mantiene la cantidad anterior.
     - …y continúa el caso de uso.
   - *Excepción «Proveedor sin precio»*: si el actor Podólogo cambia una línea a un proveedor en el que el producto no tiene precio:
     - **El sistema** lo informa y mantiene el proveedor anterior.
     - …y continúa el caso de uso.
   - *Excepción «Compra sin líneas»*: si el actor Podólogo quita todas las líneas:
     - **El sistema** no registra ningún pedido.
     - …y termina.
3. **El sistema** recalcula los importes y los gastos de envío.
   - *Excepción «Pedido mínimo no alcanzado»*: si un pedido no alcanza el pedido mínimo de su proveedor:
     - **El sistema** indica el importe que falta y el coste de los gastos de envío.
     - …y continúa el caso de uso.
4. **Podólogo** acepta la compra.
   - *Excepción «Seguir modificando»*: si el actor Podólogo quiere seguir modificando la compra:
     - …y continúa el caso de uso.
   - *Excepción «Sugerencia descartada»*: si el actor Podólogo descarta la sugerencia:
     - **El sistema** no registra ningún pedido.
     - …y termina.
5. **El sistema** registra un pedido por proveedor, todos con la misma fecha de realización y con el precio de cada línea congelado, como pendientes de recibir.
   - *Excepción «Fallo al registrar los pedidos»*: si el sistema no puede registrar alguno de los pedidos:
     - **El sistema** no registra ninguno y lo informa.
     - …y termina.
6. **El sistema** informa de que la compra se ha registrado. El podólogo realiza los pedidos por sus canales habituales.

**Postcondición:** Los pedidos de la compra están registrados como pendientes de recibir y aparecen en el historial de pedidos (CU-013). El sistema no ha realizado ningún pedido ante los proveedores.

*Importancia: critical · Urgencia: medium*

> Comentario del equipo: Recoge la revisión y la aceptación que antes formaban parte de CU-009. La sugerencia nunca se impone (RN-09, RF-17). RN-16 habla de «aceptar y pagar»; el sistema no gestiona el pago ni realiza el pedido (REST-002), solo lo registra. La sugerencia no se guarda: si el podólogo sale sin aceptarla, se pierde y se genera de nuevo con CU-009. Si debe poder retomarse más tarde, el modelo necesitaría una clase para las sugerencias.

### CU-015 · Gestionar los grupos funcionales

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera crear, renombrar o eliminar un grupo funcional, o cambiar los productos que pertenecen a él.

**Rendimiento:** Paso 5: menos de 1 segundo.

**Frecuencia:** Ocasional.

**Realizaciones simultáneas:** 1

**Fuentes:** Requisitos del apartado 6.3 y entrevista con Rafael Velázquez (27/09/2026).

**Dependencias:** OBJ-02, OBJ-03, RF-11, RF-15, RN-07, RN-15, CU-008, CU-011

**Precondición:** Ninguna.

**Secuencia normal:**

1. **Podólogo** solicita al sistema gestionar los grupos funcionales.
   - *Excepción «Cancelación»*: si en cualquier paso, el actor Podólogo cancela la operación:
     - **El sistema** no modifica nada.
     - …y termina.
2. **El sistema** muestra los grupos funcionales con su número de productos, sus existencias, su stock mínimo y su producto preferido.
3. **Podólogo** solicita crear un grupo funcional e indica su nombre.
   - *Excepción «Renombrar un grupo»*: si el actor Podólogo selecciona un grupo y solicita renombrarlo:
     - **El sistema** solicita el nuevo nombre, comprueba que no está en uso y lo registra.
     - …y continúa el caso de uso.
   - *Excepción «Añadir un producto a un grupo»*: si el actor Podólogo solicita añadir un producto a un grupo:
     - **El sistema** muestra los productos de los demás grupos.
     - **Podólogo** selecciona uno de ellos.
     - **El sistema** traslada el producto al grupo, recalcula las existencias de los dos grupos y, si era el producto preferido de su grupo anterior, deja ese grupo sin producto preferido.
     - …y continúa el caso de uso.
   - *Excepción «Quitar un producto de un grupo»*: si el actor Podólogo solicita quitar un producto de un grupo:
     - **El sistema** solicita el grupo al que pasa el producto.
     - **Podólogo** indica el grupo.
     - **El sistema** traslada el producto con las mismas consecuencias que al añadirlo.
     - …y continúa el caso de uso.
   - *Excepción «Eliminar un grupo sin productos»*: si el actor Podólogo solicita eliminar un grupo sin productos:
     - **El sistema** solicita confirmación y elimina el grupo.
     - …y continúa el caso de uso.
   - *Excepción «Eliminar un grupo con productos»*: si el actor Podólogo solicita eliminar un grupo con productos:
     - **El sistema** informa de que hay que trasladar antes los productos.
     - …y termina.
4. **El sistema** comprueba que no existe otro grupo funcional con el mismo nombre.
   - *Excepción «Nombre de grupo existente»*: si ya existe un grupo funcional con ese nombre:
     - **El sistema** informa de que ya existe un grupo funcional con ese nombre.
     - …y continúa el caso de uso.
5. **El sistema** registra el grupo funcional, sin productos, sin stock mínimo y sin producto preferido.
6. **El sistema** informa de que el grupo funcional se ha creado y lo muestra.

**Postcondición:** Los grupos funcionales y sus productos reflejan los cambios realizados. Las existencias de los grupos afectados están actualizadas.

*Importancia: high · Urgencia: medium*

> Comentario del equipo: Ningún requisito funcional describe esta gestión: RF-11 y RF-15 dan por hecho que los grupos existen, y conviene añadir un requisito al apartado 6.3. Cada producto pertenece a un único grupo, así que quitar un producto de un grupo equivale a trasladarlo a otro. Si un producto pudiera quedar sin grupo, habría que revisar el modelo. El stock mínimo del grupo se fija con CU-011 y su producto preferido con CU-008.

### CU-016 · Modificar un producto *(fuera del MVP)*

### CU-017 · Eliminar un producto *(fuera del MVP)*

## Reglas de negocio

- **REGN-001 · Fecha límite uso de envase**: La fecha límite de uso de un envase es la más próxima entre la fecha de caducidad de su lote y la fecha de apertura más el periodo de validez tras la apertura. Si el envase no está abierto o el producto no tiene periodo de validez, es la fecha de caducidad.
- **REGN-002 · Control caducidad por envase**: La caducidad se controla por envase, no por unidad. Un lote pertenece a un único producto y todos sus envases comparten fecha de caducidad. Un mismo producto puede tener envases de varios lotes. Las existencias, en cambio, se cuentan en unidades (RN-10).
- **REGN-003 · Registro de control de caducidades**: La clínica debe poder mostrar en una inspección un registro de control de caducidad actualizado de todo lo que tiene en stock.
- **REGN-004 · Estado de los envases**: Un envase está siempre en uno de estos estados: «en stock» o «fuera de stock». Cuando sale del stock, se registra la causa en el motivo de retirada: caducado (ha superado su fecha límite de uso, ya sea por caducidad o por haber superado su validez tras la apertura), deterioro o agotado (consumo completo).
- **REGN-005 · Prohibición de uso**: Un envase que supere su fecha límite de uso no puede utilizarse y debe retirarse del inventario. Relacionado con: RF-06, RF-07, OBJ-01.
- **REGN-006 · Producto de preferencia**: Si un grupo funcional tiene un producto preferido, la compra sugerida incluye siempre ese producto, aunque otro del mismo grupo sea más barato. El producto preferido debe pertenecer a ese grupo funcional.
- **REGN-007 · Pedido mínimo**: El pedido sugerido debe intentar alcanzar el pedido mínimo de cada proveedor para no pagar portes. Si no lo alcanza, debe indicar el coste de los portes. Relacionado con: RF-14, RF-16, OBJ-03.
- **REGN-008 · Sugerencia no vinculante**: El sistema nunca realiza un pedido por sí mismo. El podólogo siempre lo revisa, modifica y acepta. Relacionado con: RF-17.
- **REGN-009 · Registro por QR**: El QR es una vía opcional de registro. Todo producto debe poder darse de alta también manualmente. Relacionado con: RF-01, RF-02.
- **REGN-010 · Existencias en unidades**: Las existencias de un producto se cuentan en unidades: número de envases en stock × unidades por envase. Al entrar un lote se suman sus envases × unidades por envase; al salir un envase se restan sus unidades por envase. Nunca pueden ser negativas
- **REGN-011 · Trazabilidad por lote**: Toda entrada se asocia a un lote con su fecha de caducidad. Un mismo producto puede tener varios lotes con fechas distintas. Relacionado con: RF-03.
- **REGN-012 · Compra sugerida**: Entran en la compra sugerida los productos de los grupos funcionales con stock bajo (RN-14) y los productos con envases de caducidad próxima.
- **REGN-013 · Envase abierto**: Para un mismo multidosis, habiendo otro abierto, el sistema notifica que existe otro envase abierto, aunque no prohíbe abrir el segundo.
- **REGN-014 · Stock mínimo por grupo**: Cada grupo funcional tiene un stock mínimo en unidades. El grupo tiene stock bajo cuando la suma de las existencias de sus productos baja de ese mínimo
- **REGN-015 · Registro de pedidos**: Los pedidos y sus líneas, con el precio congelado, se registran cuando el podólogo acepta y paga la compra sugerida, un pedido por proveedor. Los lotes y sus envases se registran cuando llega cada pedido, y en ese momento se rellena su fecha de entrega. Un pedido sin fecha de entrega está pendiente de recibir
- **REGN-016 · Coherencia lote-línea**: El producto de cada lote recibido debe coincidir con el producto de la línea por la que llega.
- **REGN-017 · Agrupación de pedidos**: Los pedidos que el podólogo acepta a la vez, uno por proveedor, comparten la misma fecha de realización. Los pedidos con la misma fecha de realización forman una misma compra.

## Requisitos funcionales

- **REGN-001 · Fecha límite uso de envase**: La fecha límite de uso de un envase es la más próxima entre la fecha de caducidad de su lote y la fecha de apertura más el periodo de validez tras la apertura. Si el envase no está abierto o el producto no tiene periodo de validez, es la fecha de caducidad.
- **REGN-002 · Control caducidad por envase**: La caducidad se controla por envase, no por unidad. Un lote pertenece a un único producto y todos sus envases comparten fecha de caducidad. Un mismo producto puede tener envases de varios lotes. Las existencias, en cambio, se cuentan en unidades (RN-10).
- **REGN-003 · Registro de control de caducidades**: La clínica debe poder mostrar en una inspección un registro de control de caducidad actualizado de todo lo que tiene en stock.
- **REGN-004 · Estado de los envases**: Un envase está siempre en uno de estos estados: «en stock» o «fuera de stock». Cuando sale del stock, se registra la causa en el motivo de retirada: caducado (ha superado su fecha límite de uso, ya sea por caducidad o por haber superado su validez tras la apertura), deterioro o agotado (consumo completo).
- **REGN-005 · Prohibición de uso**: Un envase que supere su fecha límite de uso no puede utilizarse y debe retirarse del inventario. Relacionado con: RF-06, RF-07, OBJ-01.
- **REGN-006 · Producto de preferencia**: Si un grupo funcional tiene un producto preferido, la compra sugerida incluye siempre ese producto, aunque otro del mismo grupo sea más barato. El producto preferido debe pertenecer a ese grupo funcional.
- **REGN-007 · Pedido mínimo**: El pedido sugerido debe intentar alcanzar el pedido mínimo de cada proveedor para no pagar portes. Si no lo alcanza, debe indicar el coste de los portes. Relacionado con: RF-14, RF-16, OBJ-03.
- **REGN-008 · Sugerencia no vinculante**: El sistema nunca realiza un pedido por sí mismo. El podólogo siempre lo revisa, modifica y acepta. Relacionado con: RF-17.
- **REGN-009 · Registro por QR**: El QR es una vía opcional de registro. Todo producto debe poder darse de alta también manualmente. Relacionado con: RF-01, RF-02.
- **REGN-010 · Existencias en unidades**: Las existencias de un producto se cuentan en unidades: número de envases en stock × unidades por envase. Al entrar un lote se suman sus envases × unidades por envase; al salir un envase se restan sus unidades por envase. Nunca pueden ser negativas
- **REGN-011 · Trazabilidad por lote**: Toda entrada se asocia a un lote con su fecha de caducidad. Un mismo producto puede tener varios lotes con fechas distintas. Relacionado con: RF-03.
- **REGN-012 · Compra sugerida**: Entran en la compra sugerida los productos de los grupos funcionales con stock bajo (RN-14) y los productos con envases de caducidad próxima.
- **REGN-013 · Envase abierto**: Para un mismo multidosis, habiendo otro abierto, el sistema notifica que existe otro envase abierto, aunque no prohíbe abrir el segundo.
- **REGN-014 · Stock mínimo por grupo**: Cada grupo funcional tiene un stock mínimo en unidades. El grupo tiene stock bajo cuando la suma de las existencias de sus productos baja de ese mínimo
- **REGN-015 · Registro de pedidos**: Los pedidos y sus líneas, con el precio congelado, se registran cuando el podólogo acepta y paga la compra sugerida, un pedido por proveedor. Los lotes y sus envases se registran cuando llega cada pedido, y en ese momento se rellena su fecha de entrega. Un pedido sin fecha de entrega está pendiente de recibir
- **REGN-016 · Coherencia lote-línea**: El producto de cada lote recibido debe coincidir con el producto de la línea por la que llega.
- **REGN-017 · Agrupación de pedidos**: Los pedidos que el podólogo acepta a la vez, uno por proveedor, comparten la misma fecha de realización. Los pedidos con la misma fecha de realización forman una misma compra.
- **RQF-001 · Alta de productos**: El sistema deberá permitir al podólogo registrar productos con su nombre, marca, unidades por envase y restricciones de conservación.
- **RQF-002 · Registro mediante código QR** *(fuera del MVP)*: El sistema deberá permitir registrar entradas de  producto escaneando su código QR y extraer de él la caducidad, la cantidad y las condiciones de conservación.
- **RQF-003 · Registro de entradas**: El sistema deberá permitir registrar la entrada de envases de un producto con su número de lote, fecha de caducidad, cantidad y proveedor, normalmente al recibir un pedido
- **RQF-004 · Registro de apertura**: El sistema deberá permitir registrar la fecha de apertura de un envase y su periodo de validez tras la apertura (por ejemplo, 6 o 12 meses).
- **RQF-005 · Cálculo de la fecha límite de uso**: El sistema deberá calcular automáticamente la fecha límite de uso de cada envase como la más temprana entre su fecha de caducidad y el fin de su periodo de validez tras la apertura.
- **RQF-006 · Detección de caducados**: El sistema deberá marcar como caducado un envase cuya fecha límite de uso haya pasado y notificar al podólogo para que lo retire.
- **RQF-007 · Registro de retiradas**: El sistema deberá permitir registrar la retirada de un envase y su motivo (caducado, deterioro o agotado). Al retirarse, el envase pasa de «en stock» a «fuera de stock».
- **RQF-008 · Consulta del inventario**: El sistema deberá permitir consultar, para cada producto, toda la información en relación al mismo.
- **RQF-009 · Listado de próximas caducidades**: El sistema deberá mostrar una lista de productos ordenada de más próxima a más lejana fecha límite de uso.
- **RQF-010 · Cálculo automático de existencias**: El sistema deberá actualizar las existencias de cada producto a partir de las entradas y salidas registradas.
- **RQF-011 · Registro de stock mínimo por grupo funcional**: El sistema deberá permitir establecer un stock mínimo, en unidades, para cada grupo funcional.
- **RQF-012 · Alertas escalonadas de caducidad**: El sistema deberá avisar al podólogo por correo electrónico cuando falte un mes, 15 días y 3 días para la fecha límite de uso de un envase. El último aviso tendrá mayor prioridad que el resto.
- **RQF-013 · Alertas de stock bajo**: El sistema deberá avisar al podólogo cuando la suma de las existencias de los productos de un grupo funcional baje de su stock mínimo.
- **RQF-014 · Registro de proveedores**: El sistema deberá permitir registrar proveedores con su nombre, correo, teléfono, URL e importe de pedido mínimo para no pagar portes.
- **RQF-015 · Producto preferido**: El sistema deberá permitir elegir, para cada grupo funcional, un producto preferido.
- **RQF-016 · Compra sugerida a petición**: El sistema deberá generar, cuando el podólogo lo solicite, un pedido sugerido con los productos de los grupos funcionales con stock bajo y los productos con envases de caducidad próxima. Tendrá en cuenta el producto preferido de cada grupo funcional, el pedido mínimo de cada proveedor, el precio total y el número de proveedores.
- **RQF-017 · Revisión de la sugerencia**: El sistema deberá permitir al podólogo revisar y modificar la compra sugerida antes de aceptarla. La sugerencia nunca se impone.
- **RQF-018 · Sugerencia a partir de alertas**: El sistema deberá ofrecer generar una compra sugerida a partir de una alerta de caducidad o de stock bajo.
- **RQF-019 · Productos habituales por marca**: Al seleccionar una marca, el sistema deberá mostrar los productos que el podólogo prefiere de esa marca..
- **RQF-020 · Historial de pedidos**: El sistema deberá registrar los pedidos de forma centralizada y permitir consultar su historial.
- **RQF-021 · Restricciones de conservación**: El sistema deberá permitir registrar una temperatura máxima para cada producto y mostrarlas al consultarlo.

## Requisitos no funcionales

- **RQNF-001 · Fiabilidad de las alertas escalonadas**: El sistema debe ser infalible a la hora de calcular las fechas de caducidad y de notificar de manera periódica al usuario mediante avisos al mes, a los 15 días y al límite de la fecha.
- **RQNF-002 · Integridad de datos críticos**: La base de datos debe almacenar de forma segura y sin pérdida de información todos los datos sensibles del inventario. Esto incluye la correcta preservación de las restricciones de conservación registradas (como temperaturas máximas o necesidad de cadena de frío).
- **RQNF-003 · Interfaz intuitiva**: El sistema debe contar con una interfaz que agilice su uso y que sea fácil de entender.
- **RQNF-004 · Automatización**: El sistema debe realizar una monitorización del inventario de manera independiente sin involucrar ninguna acción del usuario.
- **RQNF-005 · Rendimiento optimizado**: El sistema debe ser capaz de ejecutarse en dispositivos de gama baja sin afectar su rendimiento en la medida de lo posible.
- **RQNF-006 · Eficiencia del Algoritmo de Compra Inteligente**: El sistema debe calcular las sugerencias de compra en un tiempo de respuesta razonable.
- **RQNF-007 · Conexiones externas**: El sistema deber ser capaz de conectarse a redes Wi-Fi, además de poder leer códigos QR.
- **RQNF-008 · Disponibilidad para inspecciones legales**: El sistema debe garantizar que el registro de control de caducidades esté siempre disponible y actualizado en tiempo real. Esto es indispensable para cumplir con las exigencias sanitarias de la Consejería de Salud (CS).

## Restricciones técnicas

- **REST-002 · Compra no automatizada**: El sistema solo sugerirá carritos de compra. La aprobación y el envío del pedido los realizará siempre el podólogo por los canales actuales. No se realizarán compras automáticas.
- **REST-003 · Datos de proveedores introducidos manualmente**: No se garantiza el acceso por API a los catálogos y precios de los proveedores. Productos, precios, pedidos mínimos y proveedores preferentes se introducirán manualmente en el sistema.
- **REST-004 · Alertas automáticas sin intervención del usuario**: Las alertas de caducidad y stock mínimo se generarán de forma automática y periódica, sin que el podólogo tenga que revisar el inventario. El canal de entrega está pendiente de acordar con el cliente.
- **REST-005 · Control por envase, no por unidad**: El material fungible se controlará por envase completo, no unidad a unidad. La fecha de caducidad es la de la caja y la baja se registra cuando esta se agota.
- **REST-006 · Una fecha de caducidad por lote**: Un mismo producto puede tener existencias de varios lotes con fechas de caducidad distintas. El sistema deberá registrar y controlar cada lote por separado.
- **REST-007 · Alertas escalonadas con plazos fijados por el cliente**: Los avisos de caducidad seguirán la secuencia pedida por el cliente: un mes antes, 15 días antes y alerta límite si el producto no se ha repuesto o dado de baja.
- **REST-008 · Restricciones especiales genéricas**: Las condiciones de conservación se registrarán como un campo genérico de “restricción especial” por producto, y no solo como temperatura. El caso inicial es la temperatura máxima de conservación, y deberá distinguirse además el producto termolábil que requiere cadena de frío.
- **REST-009 · Productos con distintas marcas y proveedores**: Un mismo producto puede existir en varias marcas y ofrecerlo varios proveedores a precios distintos. El sistema deberá permitir asociar a cada producto su marca y su proveedor preferente, y respetarlos como restricción en las sugerencias de compra.

## Requisitos de integración

- **RINT-001 · Integración con servicio de correo electrónico (Notificaciones externas)**: El sistema deberá integrarse con un servidor o protocolo de correo electrónico para el envío automático de las alertas escalonadas de caducidad (a falta de 1 mes, 15 días y 3 días) y las alertas de rotura de stock mínimo al correo electrónico del podólogo.
- **RINT-002 · Integración con dispositivos de lectura de códigos QR / Cámara** *(fuera del MVP)*: El sistema deberá integrarse con periféricos de entrada de vídeo o escáneres ópticos (lector de códigos mediante USB/Wi-Fi local o cámara de dispositivo móvil/portátil) para capturar y decodificar códigos QR durante el alta y registro de entrada de envases.
- **RINT-003 · Integración con el subsistema de impresión y exportación documental** *(fuera del MVP)*: El sistema deberá integrarse con los servicios de impresión del sistema operativo y generación de archivos (PDF/hoja de cálculo) para permitir exportar o imprimir en cualquier momento el registro actualizado de control de caducidades exigido en las inspecciones de la Consejería de Salud, así como los resúmenes de compra sugerida para que el podólogo los envíe a sus comerciales por WhatsApp o correo.
- **RINT-004 · Consulta en tiempo real a catálogos de proveedores** *(fuera del MVP)*: El sistema deberá integrarse con las plataformas web de los proveedores (a través de sus direcciones URL o interfaces API registradas) para consultar en tiempo real la disponibilidad y el precio de los productos necesarios en el momento de calcular una compra sugerida, sin almacenar previamente sus catálogos en la base de datos.
- **RINT-005 · Independencia respecto al CRM clínico actual (NMProgram)**: El sistema funcionará de manera independiente y desacoplada respecto al software actual de gestión de pacientes y agenda de la clínica (NMProgram), coexistiendo en el mismo equipo informático de sobremesa sin requerir integración con la base de datos de historias clínicas ni comprometer el rendimiento del hardware.

## Glosario del dominio

- **Administrador**: persona responsable de la gestión administrativa de la clínica, incluido el control del stock y la compra de material a los proveedores.
- **Almacén**: lugar de la clínica donde se depositan los productos al recibirse, antes de trasladarse al gabinete.
- **Autorización sanitaria de funcionamiento**: permiso que concede la administración autonómica para que un centro sanitario pueda desarrollar su actividad. Tiene una vigencia limitada y debe renovarse periódicamente.
- **Cadena de frío**: mantenimiento ininterrumpido de un producto dentro de un rango de temperatura refrigerada, desde su fabricación hasta su uso.
- **Caducidad de la esterilización**: fecha a partir de la cual el instrumental esterilizado deja de considerarse estéril y debe volver a esterilizarse antes de usarse.
- **Casa comercial**: ver Proveedor
- **Consejería de Salud**: órgano de la Junta de Andalucía competente en materia sanitaria, encargado, entre otras funciones, de autorizar e inspeccionar los centros sanitarios.
- **Entrada**: movimiento que incrementa las existencias de un producto, normalmente por la recepción de un pedido.
- **Envase**: recipiente o caja en que se adquiere y se controla un producto, que puede contener varias unidades.
- **Envase multidosis**: envase que contiene producto suficiente para varios usos, como un frasco de antiséptico.
- **Existencias (stock)**: cantidad disponible de un producto en un momento dado.
- **Fecha de caducidad**: fecha establecida por el fabricante a partir de la cual un producto no debe utilizarse.
- **Fecha límite de uso**: fecha a partir de la cual un producto deja de poder utilizarse. Es la más temprana entre su fecha de caducidad, el fin de su periodo de validez tras la apertura y, en el instrumental, la caducidad de la esterilización.
- **Gabinete**: sala de la clínica donde el podólogo atiende a los pacientes y donde se guardan los productos en uso.
- **Gastos de envío**: importe que cobra el proveedor por el transporte de un pedido.
- **Inspección sanitaria**: visita de la administración sanitaria a un centro para comprobar que cumple los requisitos exigidos, con motivo de su autorización, de su renovación o sin previo aviso.
- **Instrumental reutilizable**: herramientas que no se desechan tras su uso, sino que se limpian y esterilizan para volver a utilizarse, como mangos de bisturí, alicates o tijeras.
- **Inventario**: conjunto de productos de los que dispone el centro, junto con sus existencias.
- **Lote**: conjunto de envases de un producto fabricados en las mismas condiciones, que comparten fecha de caducidad.
- **Marca**: nombre comercial bajo el que un fabricante comercializa un producto.
- **Material fungible**: material de un solo uso que se consume o desecha tras utilizarse, como guantes, gasas o vendas.
- **Medicamento**: sustancia con propiedades para prevenir o tratar enfermedades, sujeta a la regulación farmacéutica.
- **Pedido**: solicitud de compra de uno o varios productos a un proveedor.
- **Pedido mínimo**: importe a partir del cual un proveedor no cobra gastos de envío.
- **Periodo de validez tras la apertura**: tiempo durante el cual un producto puede usarse desde que se abre su envase, independientemente de su fecha de caducidad.
- **Podología**: rama de las ciencias de la salud que estudia, diagnostica y trata las afecciones y deformidades del pie.
- **Podólogo**: profesional sanitario con titulación universitaria en podología.
- **Producto termolábil**: producto que se altera con la temperatura y necesita mantener la cadena de frío.
- **Proveedor**: empresa que suministra productos a la consulta, como una casa comercial o una farmacia.
- **Proveedor preferente**: proveedor al que el profesional compra siempre un producto determinado, aunque otros también lo ofrezcan.
- **Registro de control de caducidad**: documento en el que el centro anota las fechas de caducidad de sus productos, exigible durante una inspección sanitaria.
- **Retirada**: salida de un producto de las existencias por haber caducado, haberse deteriorado o haber superado su periodo de validez tras la apertura.
- **Rotación**: frecuencia con la que un producto se consume y se repone. Un producto de baja rotación se consume con poca frecuencia.
- **Rotura de stock**: situación en la que un producto se agota sin haberse repuesto.
- **Salida**: movimiento que reduce las existencias de un producto, por consumo o por retirada.
- **Temperatura máxima de conservación**: temperatura que un producto no debe superar para conservar sus propiedades, aunque no requiera refrigeración.
