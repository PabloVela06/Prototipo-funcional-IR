# Requisitos del MVP (instantánea de PROTEUS)

> Generado por `scripts/exportar_proteus.py` el 26/11/2026 desde el ERS de
> MADEJA IR. **No editar a mano**: cambiar en PROTEUS y volver a exportar.
> Los IDs (CU-xxx, REGN-xxx…) son los de PROTEUS; citarlos en tests y commits.

Todas las citas usan ya los códigos de PROTEUS (REGN, RQF, RQNF, RINT, OBJN): la
numeración antigua (RN-xx, RF-xx…) se sustituyó en PROTEUS el 26/11/2026 (ADR-005).

## Alcance

Fuera del MVP (ver `docs/decisiones/ADR-004-alcance.md`): CU-016, CU-017, RINT-002, RINT-003, RQF-002.

## Objetivos de negocio

- **OBJN-001 · Maximizar el control de la vida útil**: Realizar un seguimiento de la fecha límite de uso de los medicamentos y el material fungible y del periodo de validez tras la apertura de los envases multidosis. Así el registro de control de caducidad estará siempre disponible ante una inspección sanitaria de la CS, y se aprovechará al máximo la vida útil de los productos y se reducirán las retiradas.
- **OBJN-002 · Optimizar la gestión de stock e inventario**: Mantener un registro automatizado de las existencias de cada producto en almacén y gabinete, con sus entradas y salidas, y establecer alertas de umbral mínimo para evitar la rotura de stock de productos clave, en especial los de baja rotación.
- **OBJN-003 · Optimizar el proceso de compra**: Reducir el tiempo que el Podólogo dedica a revisar el inventario y los pedidos anteriores, mediante un algoritmo que sugiera pedidos que alcancen el pedido mínimo de cada proveedor y eviten gastos de envío. La sugerencia tendrá en cuenta el proveedor preferente de ciertos productos y la comparación de precios entre proveedores, para ahorrar tiempo y dinero.
- **OBJN-004 · Minimizar la carga administrativa del profesional**: Centralizar y automatizar las tareas de gestión de inventario y pedidos que hoy hace el Podólogo/Administrador a mano, para maximizar sus horas de atención al paciente, aumentar la rentabilidad y reducir su desgaste diario.
- **OBJN-005 · Maximizar la integridad y seguridad de los materiales**: Facilitar el registro de la temperatura máxima de conservación de los productos que la tengan y mostrarla al consultarlos, para preservar su eficacia clínica, evitar pérdidas económicas por deterioro y cumplir la normativa sanitaria.

## Actores del sistema

- **ACT-001 · Podólogo**: Usuario único del sistema (Rafael Velázquez). Da de alta, modifica y elimina productos, registra proveedores, organiza los grupos funcionales, registra entradas, aperturas y retiradas, consulta el inventario, establece sus preferencias y su stock mínimo, y revisa y acepta las compras sugeridas.
- **ACT-002 · Tiempo**: Representa la revisión periódica y automática del inventario que el sistema realiza sin intervención del usuario (RQNF-001, REST-004).

## Casos de uso

### CU-001 · Registrar la entrada de un pedido

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo reciba en la clínica un pedido realizado a un proveedor, o un envío con parte de él.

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
3. **Podólogo** selecciona el pedido recibido e indica la fecha de recepción del envío, que por defecto es la fecha actual.
4. **El sistema** muestra las líneas del pedido con su producto, los envases pedidos, los ya recibidos en envíos anteriores y los que faltan.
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
   - *Excepción «Envío incompleto»*: si el número de envases recibidos de una línea es menor que el de los que faltan por recibir:
     - **El sistema** muestra la diferencia, informa de que esa línea quedará pendiente por los envases que faltan y solicita confirmación.
     - …y continúa el caso de uso.
   - *Excepción «Cerrar el pedido como incompleto»*: si el actor Podólogo indica que el proveedor no enviará los envases que faltan:
     - **El sistema** deja de esperar los envases que faltan y registra la fecha de entrega del pedido, que queda cerrado como incompleto (REGN-015).
     - …y continúa el caso de uso.
7. **El sistema** registra cada lote asociado al producto de su línea y con su fecha de recepción, crea sus envases en estado «en stock» y actualiza las existencias. Si con este envío todas las líneas del pedido quedan completas, registra la fecha de entrega del pedido; si no, el pedido sigue pendiente de recibir (REGN-015).
8. **El sistema** informa de que la entrada se ha registrado e indica si el pedido ha quedado completo o sigue pendiente de recibir.

**Postcondición:** Los lotes y envases recibidos están registrados en stock con su fecha de recepción y las existencias están actualizadas. Si el pedido ha quedado completo o se ha cerrado como incompleto, tiene fecha de entrega; si no, sigue pendiente de recibir lo que falta.

*Importancia: critical · Urgencia: high*

> Comentario del equipo: El código QR es una vía opcional (REGN-009). Un pedido puede llegar en varios envíos (REGN-015).

### CU-002 · Consultar el inventario

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera conocer el estado de sus productos, sus existencias y sus caducidades, o mostrar el registro de control de caducidad en una inspección.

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

> Comentario del equipo: Incluye el listado de próximas caducidades (RQF-009), que es el registro exigible en una inspección (REGN-003).

### CU-003 · Registrar la apertura de un envase

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo abra un envase multidosis.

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

> Comentario del equipo: RQF-004 habla de registrar el periodo de validez al abrir, pero el modelo conceptual lo guarda en el producto, por lo que aquí solo se registra la fecha de apertura.

### CU-004 · Registrar la retirada de un envase

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo agote un envase o lo retire por caducado o deteriorado.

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

> Comentario del equipo: El consumo completo es una retirada con motivo «agotado» (REGN-004), y el mismo caso de uso cubre la retirada de envases caducados o deteriorados.

### CU-005 · Avisar de la proximidad de caducidad

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando llegue la hora programada de la revisión diaria del inventario.

**Precondición:** El usuario tiene un correo electrónico registrado.

**Secuencia normal:**

1. **Tiempo** inicia la revisión diaria del inventario.
2. **El sistema** calcula la fecha límite de uso de cada envase en stock.
3. **El sistema** selecciona los envases que han alcanzado un umbral de 30, 15 o 3 días hasta su fecha límite de uso y de cuyo umbral todavía no ha avisado. Si un envase ha alcanzado varios umbrales desde la última revisión, solo se considera el más próximo a la fecha límite de uso. El umbral de 0 días (envase caducado) lo trata CU-006.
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

> Comentario del equipo: Quien inicia el caso de uso es el sistema por tiempo, no el podólogo. El paso 3 dice «ha alcanzado un umbral» y no «faltan exactamente 30 días», para que un aviso no se pierda si el equipo estuvo apagado (RQNF-004).

### CU-006 · Detectar envases caducados

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando llegue la hora programada de la revisión diaria del inventario.

**Precondición:** El usuario tiene un correo electrónico registrado.

**Secuencia normal:**

1. **Tiempo** inicia la revisión diaria del inventario.
2. **El sistema** selecciona los envases en stock cuya fecha límite de uso ya ha pasado.
   - *Excepción «Sin envases caducados»*: si no hay ningún envase caducado:
     - **El sistema** no envía ningún correo.
     - …y termina.
3. **El sistema** identifica cada envase seleccionado como caducado. «Caducado» no es un atributo del envase: se deduce de que su fecha límite de uso ha pasado, y el envase sigue en stock hasta que se retira (REGN-004).
4. **El sistema** envía al actor Podólogo un correo electrónico con los envases caducados para que los retire.
   - *Excepción «Fallo del correo»*: si el correo no puede enviarse:
     - **El sistema** mantiene el aviso en el panel y reintenta el envío en la siguiente revisión.
     - …y continúa el caso de uso.
5. **El sistema** muestra los envases caducados en el panel de inicio, cada uno con la opción de retirarlo (CU-004).

**Postcondición:** Los envases caducados están identificados como caducados y el podólogo ha sido avisado. Siguen en stock hasta que el podólogo registre su retirada.

*Importancia: critical · Urgencia: high*

> Comentario del equipo: La caducidad se controla por envase (REGN-002), no por producto. El sistema no retira el envase por sí mismo, porque la retirada física la hace el podólogo.

### CU-007 · Avisar de stock bajo

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando llegue la hora programada de la revisión diaria del inventario.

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

> Comentario del equipo: El stock mínimo es del grupo funcional, no del producto (REGN-014). El podólogo lo establece en CU-011 (RQF-011).

### CU-008 · Establecer el producto preferido de un grupo funcional

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera indicar qué producto, y por tanto qué marca, prefiere para un grupo funcional.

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

> Comentario del equipo: Rafael confirmó que su preferencia es de marca y no de proveedor; como cada producto pertenece a una marca, elegir el producto preferido fija también la marca. Solo puede elegirse un producto del propio grupo (REGN-006).

### CU-009 · Generar una compra sugerida

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera reponer los productos con stock bajo o con envases próximos a caducar.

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
4. **El sistema** elige para cada grupo funcional su producto preferido o, si no lo tiene, el más económico, entre los productos disponibles para la compra según los precios obtenidos (REGN-006, REGN-018).
   - *Excepción «Producto no disponible para la compra»*: si el producto preferido de un grupo, o todos los productos del grupo, no tienen precio en ningún proveedor:
     - **El sistema** considera el producto no disponible para la compra (REGN-018). Si otro producto del grupo está disponible, propone el más económico de ellos e indica que el preferido no está disponible. Si ningún producto del grupo está disponible, muestra el grupo en el bloque «No disponibles para la compra» con el motivo, no lo incluye en ningún pedido y mantiene activas sus alertas.
     - …y continúa el caso de uso.
   - *Excepción «Nada disponible para comprar»*: si ningún grupo seleccionado tiene productos disponibles para la compra:
     - **El sistema** informa de que no puede proponer ninguna compra porque ninguno de los productos a reponer está disponible en los proveedores, y no registra nada.
     - …y termina.
5. **El sistema** reparte los productos entre los proveedores buscando el menor precio total y el menor número de proveedores, e intentando alcanzar el pedido mínimo de cada uno.
6. **El sistema** muestra un pedido por proveedor con sus líneas (producto, número de envases y precio unitario), su importe, sus gastos de envío y su importe total.
   - *Excepción «Pedido mínimo no alcanzado»*: si un pedido no alcanza el pedido mínimo de su proveedor:
     - **El sistema** indica el importe que falta y el coste de los gastos de envío.
     - …y continúa el caso de uso.
7. **El sistema** Revisar, modificar y aceptar la compra sugerida

**Postcondición:** La compra sugerida está mostrada y el podólogo puede revisarla y aceptarla (CU-014). No se ha registrado ningún pedido.

*Importancia: critical · Urgencia: medium*

> Comentario del equipo: Sustituye a «Cliente solicita el diseño de un pedido personalizado». El sistema nunca compra por sí mismo (REGN-008, REST-002). Ningún dato del proveedor que cambie con el tiempo se guarda: el sistema lee de la página web de cada proveedor, a partir de la URL registrada en CU-012, los precios y la disponibilidad de los productos, el pedido mínimo y los gastos de envío, cada vez que genera una sugerencia (RINT-004, REST-003). Los precios solo se conservan en las líneas del pedido que se registra en CU-014. En la versión definitiva la lectura de las páginas la hará un agente de IA; el prototipo usa datos de prueba. La revisión, la modificación y la aceptación de la sugerencia se describen en CU-014.

### CU-010 · Dar de alta un producto

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera registrar un producto nuevo que va a empezar a controlar.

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

> Comentario del equipo: Sin este caso de uso no puede registrarse ninguna entrada (CU-001). El nombre, la marca, el grupo funcional y las unidades por envase son obligatorios; el periodo de validez tras la apertura (RQF-004) y la temperatura máxima (RQF-021) son opcionales, porque no todos los productos los tienen (REGN-001).

### CU-011 · Establecer el stock mínimo de un grupo funcional

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera indicar cuántas unidades como mínimo quiere tener de un grupo funcional antes de ser avisado de que se está quedando sin existencias.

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

> Comentario del equipo: CU-007 no puede avisar de stock bajo mientras el grupo no tenga stock mínimo. La cantidad se expresa en unidades sueltas y no en envases (REGN-010). También podría pedirse al crear un grupo (CU-015); se mantiene aparte porque es la configuración que activa CU-007.

### CU-012 · Registrar un proveedor

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera dar de alta un proveedor al que compra o piensa comprar.

**Precondición:** Ninguna.

**Secuencia normal:**

1. **Podólogo** solicita al sistema registrar un proveedor.
   - *Excepción «Cancelación»*: si en cualquier paso, el actor Podólogo cancela la operación:
     - **El sistema** no registra nada.
     - …y termina.
2. **El sistema** solicita el nombre, el correo, el teléfono y la URL.
3. **Podólogo** proporciona los datos del proveedor.
   - *Excepción «Datos opcionales sin indicar»*: si el actor Podólogo no indica el correo, el teléfono o la URL:
     - **El sistema** deja en blanco el correo o el teléfono y, si falta la URL, avisa de que no podrá incluirse en las compras sugeridas (CU-009), porque sus precios, su pedido mínimo y sus gastos de envío se leen de su página web.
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

> Comentario del equipo: CU-009 necesita al menos un proveedor registrado con URL, porque lee de su página web los precios y la disponibilidad de los productos, el pedido mínimo y los gastos de envío (RINT-004). Ninguno de esos datos se registra aquí (REST-003). La modificación de los datos de un proveedor se describe en CU-018. Ningún requisito cubre eliminar un proveedor.

### CU-013 · Consultar el historial de pedidos

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera revisar qué ha comprado, a qué proveedor y cuándo, o saber qué pedidos están pendientes de recibir.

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

> Comentario del equipo: Cubre el historial centralizado de RQF-020. Una compra es el conjunto de pedidos con la misma fecha de realización (REGN-017); el modelo conceptual no tiene una clase Compra, por lo que el sistema la obtiene agrupando pedidos. Desde aquí no se modifican ni se borran pedidos, porque su precio queda congelado al registrarlos (REGN-015).

### CU-014 · Aceptar o modificar una compra sugerida

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera ajustar la compra que le ha sugerido el sistema y aceptarla para dejar registrados sus pedidos.

**Precondición:** El sistema ha mostrado una compra sugerida (CU-009).

**Secuencia normal:**

1. **Podólogo** revisa la compra sugerida: un pedido por proveedor con sus líneas, su importe, sus gastos de envío y su importe total.
2. **Podólogo** modifica, si lo desea, las cantidades, añade o quita líneas o las cambia de proveedor.
   - *Excepción «Cantidad no válida»*: si el actor Podólogo indica una cantidad que no es un número entero mayor que cero:
     - **El sistema** indica que la cantidad no es válida y mantiene la cantidad anterior.
     - …y continúa el caso de uso.
   - *Excepción «Proveedor sin precio»*: si el actor Podólogo cambia una línea a un proveedor en el que el producto no tiene precio:
     - **El sistema** lo informa y mantiene el proveedor anterior: el precio de una línea siempre es el que publica su proveedor y nunca se introduce a mano (REGN-018, REST-003).
     - …y continúa el caso de uso.
   - *Excepción «Compra sin líneas»*: si el actor Podólogo quita todas las líneas:
     - **El sistema** no registra ningún pedido.
     - …y termina.
3. **El sistema** recalcula los importes y los gastos de envío.
   - *Excepción «Pedido mínimo no alcanzado»*: si un pedido no alcanza el pedido mínimo de su proveedor:
     - **El sistema** indica el importe que falta y el coste de los gastos de envío.
     - …y continúa el caso de uso.
4. **Podólogo** acepta la compra.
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

> Comentario del equipo: Recoge la revisión y la aceptación que antes formaban parte de CU-009. La sugerencia nunca se impone (REGN-008, RQF-017). REGN-015 habla de «aceptar y pagar»; el sistema no gestiona el pago ni realiza el pedido (REST-002), solo lo registra. La sugerencia no se guarda: si el podólogo sale sin aceptarla, se pierde y se genera de nuevo con CU-009. Si debe poder retomarse más tarde, el modelo necesitaría una clase para las sugerencias.

### CU-015 · Gestionar los grupos funcionales

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera crear, renombrar o eliminar un grupo funcional, o cambiar los productos que pertenecen a él.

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

> Comentario del equipo: La gestión está descrita en RQF-022.3. Cada producto pertenece a un único grupo, así que quitar un producto de un grupo equivale a trasladarlo a otro. Si un producto pudiera quedar sin grupo, habría que revisar el modelo. El stock mínimo del grupo se fija con CU-011 y su producto preferido con CU-008.

### CU-016 · Modificar un producto *(fuera del MVP)*

### CU-017 · Eliminar un producto *(fuera del MVP)*

### CU-018 · Modificar un proveedor

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera cambiar los datos de contacto de un proveedor registrado.

**Rendimiento:** Paso 6: menos de 1 segundo.

**Frecuencia:** Ocasional.

**Realizaciones simultáneas:** 1

**Dependencias:** RQF-014, REST-003, RINT-004, CU-012

**Precondición:** Existe al menos un proveedor registrado.

**Secuencia normal:**

1. **Podólogo** solicita al sistema modificar los datos de un proveedor.
   - *Excepción «Cancelación»*: si en cualquier paso, el actor Podólogo cancela la operación:
     - **El sistema** no modifica nada.
     - …y termina.
2. **El sistema** muestra los proveedores registrados.
3. **Podólogo** selecciona el proveedor que quiere modificar.
4. **El sistema** muestra el nombre, el correo, el teléfono y la URL de la página web del proveedor, listos para modificarse.
5. **Podólogo** modifica los datos del proveedor y confirma los cambios.
6. **El sistema** comprueba que los datos son válidos y que ningún otro proveedor tiene el mismo nombre, y registra los cambios.
   - *Excepción «Datos incorrectos»*: si falta el nombre o el correo o la URL no tienen un formato válido:
     - **El sistema** indica los campos incorrectos.
     - …y continúa el caso de uso.
   - *Excepción «Nombre en uso»*: si otro proveedor registrado tiene el mismo nombre:
     - **El sistema** informa de que ya existe otro proveedor con ese nombre y mantiene los datos anteriores.
     - …y continúa el caso de uso.
7. **El sistema** informa de que los datos del proveedor se han guardado correctamente.

**Postcondición:** El proveedor tiene sus datos de contacto actualizados. Sus pedidos registrados no cambian.

*Importancia: medium · Urgencia: low*

> Comentario del equipo: Cubre el diálogo «Editar proveedor» de la pantalla 08, que no tenía caso de uso. Solo se modifican los datos de contacto: el pedido mínimo, los gastos de envío y los precios se leen de la página web del proveedor (REST-003).

### CU-019 · Registrar una marca

El sistema deberá comportarse tal como se describe en el siguiente caso de uso cuando el podólogo quiera registrar una marca nueva desde el catálogo.

**Rendimiento:** Paso 4: menos de 1 segundo.

**Frecuencia:** Ocasional (al configurar el sistema).

**Realizaciones simultáneas:** 1

**Dependencias:** RQF-001, RQF-019, CU-010

**Precondición:** Ninguna.

**Secuencia normal:**

1. **Podólogo** solicita al sistema registrar una marca.
   - *Excepción «Cancelación»*: si en cualquier paso, el actor Podólogo cancela la operación:
     - **El sistema** no registra nada.
     - …y termina.
2. **El sistema** solicita el nombre de la marca.
3. **Podólogo** indica el nombre de la marca y confirma.
4. **El sistema** comprueba que el nombre no está vacío y que no existe otra marca con ese nombre, y registra la marca.
   - *Excepción «Nombre vacío»*: si el actor Podólogo no indica ningún nombre:
     - **El sistema** marca el nombre como campo obligatorio y vuelve a solicitarlo.
     - …y continúa el caso de uso.
   - *Excepción «Marca duplicada»*: si ya existe una marca con ese nombre:
     - **El sistema** informa de que ya existe una marca con ese nombre y no registra una segunda.
     - …y termina.
5. **El sistema** informa de que la marca se ha registrado y la muestra en la fila de marcas del catálogo.

**Postcondición:** La marca está registrada y puede asignarse a productos (CU-010) y consultarse en el catálogo (RQF-019).

*Importancia: medium · Urgencia: low*

> Comentario del equipo: Cubre el diálogo «Nueva marca» de la pantalla 09, que no tenía caso de uso. También puede registrarse una marca durante el alta de un producto (CU-010, excepción «Marca no registrada»).

## Requisitos generales

- **RQG-001 · Monitorizar fechas de caducidad**: El sistema deberá llevar el control de la fecha de caducidad de cada lote y envase registrado, así como del periodo de validez tras la apertura cuando aplique, determinando en todo momento la fecha límite de uso de cada envase.
- **RQG-002 · Monitorizar el stock**: El sistema deberá contabilizar el stock en unidades y registrar las salidas por envases, comparando las existencias actuales de cada grupo funcional con su stock mínimo establecido.
- **RQG-003 · Generar alertas por caducidad**: El sistema deberá evaluar periódicamente las fechas límite de uso de los envases en stock para avisar al podólogo a 30, 15 y 3 días de su fecha límite de uso, y detectar los envases que ya la han alcanzado (0 días), incluido el plazo tras la apertura.
- **RQG-004 · Generar alertas por stock**: El sistema deberá detectar cuándo las existencias de un grupo funcional caen por debajo de su stock mínimo, notificando al podólogo para prevenir roturas de stock en la clínica.
- **RQG-005 · Generar compra sugerida**: El sistema deberá elaborar, a petición del podólogo (de forma directa o a partir de una alerta de stock o de caducidad), propuestas de pedido optimizadas que consulten en tiempo real la disponibilidad, los precios y las condiciones de los proveedores, para respetar sus preferencias y alcanzar el pedido mínimo, quedando siempre sujetas a su revisión y aprobación final.

## Reglas de negocio

- **REGN-001 · Fecha límite uso de envase**: La fecha límite de uso de un envase es la más próxima entre la fecha de caducidad de su lote y la fecha de apertura más el periodo de validez tras la apertura. Si el envase no está abierto o el producto no tiene periodo de validez, es la fecha de caducidad.
- **REGN-002 · Control caducidad por envase**: La caducidad se controla por envase, no por unidad. Un lote pertenece a un único producto y todos sus envases comparten fecha de caducidad. Un mismo producto puede tener envases de varios lotes. Las existencias, en cambio, se cuentan en unidades (REGN-010).
- **REGN-003 · Registro de control de caducidades**: La clínica debe poder mostrar en una inspección un registro de control de caducidad actualizado de todo lo que tiene en stock.
- **REGN-004 · Estado de los envases**: Un envase está siempre en uno de estos estados: «en stock» o «fuera de stock». Cuando sale del stock, se registra la causa en el motivo de retirada: caducado (ha superado su fecha límite de uso, ya sea por caducidad o por haber superado su validez tras la apertura), deterioro o agotado (consumo completo).
- **REGN-005 · Prohibición de uso**: Un envase que supere su fecha límite de uso no puede utilizarse y debe retirarse del inventario. Relacionado con: RQF-006, RQF-007, OBJN-001.
- **REGN-006 · Producto de preferencia**: Si un grupo funcional tiene un producto preferido, la compra sugerida incluye siempre ese producto, aunque otro del mismo grupo sea más barato, siempre que esté disponible para la compra. Si no lo está, propone el producto disponible más económico del grupo e indica que el preferido no está disponible (REGN-018). El producto preferido debe pertenecer a ese grupo funcional.
- **REGN-007 · Pedido mínimo**: El pedido sugerido debe intentar alcanzar el pedido mínimo de cada proveedor para no pagar portes. Si no lo alcanza, debe indicar el coste de los portes. Relacionado con: RQF-014, RQF-016, OBJN-003.
- **REGN-008 · Sugerencia no vinculante**: El sistema nunca realiza un pedido por sí mismo. El podólogo siempre lo revisa, modifica y acepta. Relacionado con: RQF-017.
- **REGN-009 · Registro por QR**: El QR es una vía opcional de registro. Todo producto debe poder darse de alta también manualmente. Relacionado con: RQF-001, RQF-002.
- **REGN-010 · Existencias en unidades**: Las existencias de un producto se cuentan en unidades: número de envases en stock × unidades por envase. Al entrar un lote se suman sus envases × unidades por envase; al salir un envase se restan sus unidades por envase. Nunca pueden ser negativas
- **REGN-011 · Trazabilidad por lote**: Toda entrada se asocia a un lote con su fecha de caducidad. Un mismo producto puede tener varios lotes con fechas distintas. Relacionado con: RQF-003.
- **REGN-012 · Compra sugerida**: Entran en la compra sugerida los productos de los grupos funcionales con stock bajo (REGN-014) y los productos con envases de caducidad próxima.
- **REGN-013 · Envase abierto**: Para un mismo multidosis, habiendo otro abierto, el sistema notifica que existe otro envase abierto, aunque no prohíbe abrir el segundo.
- **REGN-014 · Stock mínimo por grupo**: Cada grupo funcional tiene un stock mínimo en unidades. El grupo tiene stock bajo cuando la suma de las existencias de sus productos baja de ese mínimo
- **REGN-015 · Registro de pedidos**: Los pedidos y sus líneas, con el precio congelado, se registran cuando el podólogo acepta la compra sugerida, un pedido por proveedor. Un pedido puede llegar en varios envíos: los lotes y sus envases se registran al recibir cada envío, con su fecha de recepción. El pedido queda pendiente de recibir hasta que todas sus líneas tienen todos sus envases o hasta que el podólogo lo cierra como incompleto; en ese momento se rellena su fecha de entrega. Un pedido sin fecha de entrega está pendiente de recibir.
- **REGN-016 · Coherencia lote-línea**: El producto de cada lote recibido debe coincidir con el producto de la línea por la que llega.
- **REGN-017 · Agrupación de pedidos**: Los pedidos que el podólogo acepta a la vez, uno por proveedor, comparten la misma fecha de realización. Los pedidos con la misma fecha de realización forman una misma compra.
- **REGN-018 · Producto no disponible para la compra**: Un producto que no tiene precio en ningún proveedor, porque no aparece en sus páginas web o porque ninguna responde, se considera no disponible para la compra. El sistema nunca le asigna un precio ni lo incluye en un pedido, y el podólogo no puede introducirle un precio a mano (REST-003). Si es el producto preferido de su grupo, la compra sugerida propone en su lugar el producto disponible más económico del grupo e indica que el preferido no está disponible (REGN-006). Si ningún producto del grupo está disponible, el grupo se muestra aparte como no disponible para la compra y sus alertas siguen activas.
  - *Comentario:* Añadida el 26/11/2026: sustituye la antigua excepción «Producto sin precio» de CU-009, que pedía al podólogo proveedor y precio y contradecía REST-003.

## Requisitos funcionales

- **RQI-001 · Información del usuario**: Información sobre el usuario: nombre, correo, contraseña, dirección, código postal, teléfono
- **RQI-002 · Información de los productos**: El sistema deberá almacenar la información correspondiente a los productos tratados. En concreto: nombre, unidades por envase, periodo de validez tras la apertura, temperatura máxima, marca, grupo funcional al que pertenece y lotes del producto. El stock mínimo y el producto preferido se guardan en el grupo funcional (RQI-007).
- **RQI-003 · Información de los proveedores**: El sistema deberá almacenar la información correspondiente a los proveedores .En concreto: nombre, correo, teléfono, url.
- **RQI-004 · Información de las compras**: El sistema deberá almacenar la información correspondiente a las compras. En concreto: la fecha de realización, el identificador del pedido, el proveedor, el importe, los gastos de envío, el importe total, la fecha de entrega (cuando el pedido se completa o se cierra como incompleto) y, por cada línea, el producto, los envases pedidos, el precio por envase y los envases recibidos.
- **RQI-005 · Información de los envases**: El sistema deberá almacenar la información correspondiente a los envases de los productos. En concreto: si tienen stock, la fecha de apertura, su fecha límite de uso, su fecha de caducidad y el motivo de su retirada
- **RQI-006 · Información de los lotes**: El sistema deberá almacenar la información correspondiente a los lotes comprados. En concreto: el número, la fecha de caducidad, la fecha de recepción, el producto al que pertenece y, si llegó por un pedido, la línea de pedido por la que llegó.
- **RQI-007 · Información de los grupos funcionales**: El sistema deberá almacenar la información correspondiente a los grupos funcionales. En concreto: el nombre, el stock mínimo en unidades, el producto preferido y los productos que lo forman.
- **RQI-008 · Información de las marcas**: El sistema deberá almacenar la información correspondiente a las marcas. En concreto: el nombre y los productos de la marca.
- **REGN-001 · Fecha límite uso de envase**: La fecha límite de uso de un envase es la más próxima entre la fecha de caducidad de su lote y la fecha de apertura más el periodo de validez tras la apertura. Si el envase no está abierto o el producto no tiene periodo de validez, es la fecha de caducidad.
- **REGN-002 · Control caducidad por envase**: La caducidad se controla por envase, no por unidad. Un lote pertenece a un único producto y todos sus envases comparten fecha de caducidad. Un mismo producto puede tener envases de varios lotes. Las existencias, en cambio, se cuentan en unidades (REGN-010).
- **REGN-003 · Registro de control de caducidades**: La clínica debe poder mostrar en una inspección un registro de control de caducidad actualizado de todo lo que tiene en stock.
- **REGN-004 · Estado de los envases**: Un envase está siempre en uno de estos estados: «en stock» o «fuera de stock». Cuando sale del stock, se registra la causa en el motivo de retirada: caducado (ha superado su fecha límite de uso, ya sea por caducidad o por haber superado su validez tras la apertura), deterioro o agotado (consumo completo).
- **REGN-005 · Prohibición de uso**: Un envase que supere su fecha límite de uso no puede utilizarse y debe retirarse del inventario. Relacionado con: RQF-006, RQF-007, OBJN-001.
- **REGN-006 · Producto de preferencia**: Si un grupo funcional tiene un producto preferido, la compra sugerida incluye siempre ese producto, aunque otro del mismo grupo sea más barato, siempre que esté disponible para la compra. Si no lo está, propone el producto disponible más económico del grupo e indica que el preferido no está disponible (REGN-018). El producto preferido debe pertenecer a ese grupo funcional.
- **REGN-007 · Pedido mínimo**: El pedido sugerido debe intentar alcanzar el pedido mínimo de cada proveedor para no pagar portes. Si no lo alcanza, debe indicar el coste de los portes. Relacionado con: RQF-014, RQF-016, OBJN-003.
- **REGN-008 · Sugerencia no vinculante**: El sistema nunca realiza un pedido por sí mismo. El podólogo siempre lo revisa, modifica y acepta. Relacionado con: RQF-017.
- **REGN-009 · Registro por QR**: El QR es una vía opcional de registro. Todo producto debe poder darse de alta también manualmente. Relacionado con: RQF-001, RQF-002.
- **REGN-010 · Existencias en unidades**: Las existencias de un producto se cuentan en unidades: número de envases en stock × unidades por envase. Al entrar un lote se suman sus envases × unidades por envase; al salir un envase se restan sus unidades por envase. Nunca pueden ser negativas
- **REGN-011 · Trazabilidad por lote**: Toda entrada se asocia a un lote con su fecha de caducidad. Un mismo producto puede tener varios lotes con fechas distintas. Relacionado con: RQF-003.
- **REGN-012 · Compra sugerida**: Entran en la compra sugerida los productos de los grupos funcionales con stock bajo (REGN-014) y los productos con envases de caducidad próxima.
- **REGN-013 · Envase abierto**: Para un mismo multidosis, habiendo otro abierto, el sistema notifica que existe otro envase abierto, aunque no prohíbe abrir el segundo.
- **REGN-014 · Stock mínimo por grupo**: Cada grupo funcional tiene un stock mínimo en unidades. El grupo tiene stock bajo cuando la suma de las existencias de sus productos baja de ese mínimo
- **REGN-015 · Registro de pedidos**: Los pedidos y sus líneas, con el precio congelado, se registran cuando el podólogo acepta la compra sugerida, un pedido por proveedor. Un pedido puede llegar en varios envíos: los lotes y sus envases se registran al recibir cada envío, con su fecha de recepción. El pedido queda pendiente de recibir hasta que todas sus líneas tienen todos sus envases o hasta que el podólogo lo cierra como incompleto; en ese momento se rellena su fecha de entrega. Un pedido sin fecha de entrega está pendiente de recibir.
- **REGN-016 · Coherencia lote-línea**: El producto de cada lote recibido debe coincidir con el producto de la línea por la que llega.
- **REGN-017 · Agrupación de pedidos**: Los pedidos que el podólogo acepta a la vez, uno por proveedor, comparten la misma fecha de realización. Los pedidos con la misma fecha de realización forman una misma compra.
- **REGN-018 · Producto no disponible para la compra**: Un producto que no tiene precio en ningún proveedor, porque no aparece en sus páginas web o porque ninguna responde, se considera no disponible para la compra. El sistema nunca le asigna un precio ni lo incluye en un pedido, y el podólogo no puede introducirle un precio a mano (REST-003). Si es el producto preferido de su grupo, la compra sugerida propone en su lugar el producto disponible más económico del grupo e indica que el preferido no está disponible (REGN-006). Si ningún producto del grupo está disponible, el grupo se muestra aparte como no disponible para la compra y sus alertas siguen activas.
  - *Comentario:* Añadida el 26/11/2026: sustituye la antigua excepción «Producto sin precio» de CU-009, que pedía al podólogo proveedor y precio y contradecía REST-003.
- **RQF-001 · Alta de productos**: El sistema deberá permitir al podólogo registrar productos con su nombre, marca, unidades por envase y restricciones de conservación.
- **RQF-002 · Registro mediante código QR** *(fuera del MVP)*: El sistema deberá permitir registrar entradas de  producto escaneando su código QR y extraer de él la caducidad, la cantidad y las condiciones de conservación.
- **RQF-003 · Registro de entradas**: El sistema deberá permitir registrar la entrada de envases de un producto con su número de lote, fecha de caducidad, cantidad y proveedor, normalmente al recibir un pedido
- **RQF-004 · Registro de apertura**: El sistema deberá permitir registrar la fecha de apertura de un envase. El periodo de validez tras la apertura (por ejemplo, 6 o 12 meses) es un dato del producto (RQF-001).
- **RQF-005 · Cálculo de la fecha límite de uso**: El sistema deberá calcular automáticamente la fecha límite de uso de cada envase como la más temprana entre su fecha de caducidad y el fin de su periodo de validez tras la apertura.
- **RQF-006 · Detección de caducados**: El sistema deberá marcar como caducado un envase cuya fecha límite de uso haya pasado y notificar al podólogo para que lo retire.
- **RQF-007 · Registro de retiradas**: El sistema deberá permitir registrar la retirada de un envase y su motivo (caducado, deterioro o agotado). Al retirarse, el envase pasa de «en stock» a «fuera de stock».
- **RQF-008 · Consulta del inventario**: El sistema deberá permitir consultar, para cada producto, toda la información en relación al mismo.
- **RQF-009 · Listado de próximas caducidades**: El sistema deberá mostrar una lista de productos ordenada de más próxima a más lejana fecha límite de uso.
- **RQF-010 · Cálculo automático de existencias**: El sistema deberá actualizar las existencias de cada producto a partir de las entradas y salidas registradas.
- **RQF-011 · Registro de stock mínimo por grupo funcional**: El sistema deberá permitir establecer un stock mínimo, en unidades, para cada grupo funcional.
- **RQF-012 · Alertas escalonadas de caducidad**: El sistema deberá avisar al podólogo por correo electrónico cuando falten 30, 15 y 3 días para la fecha límite de uso de un envase, y cuando esta se alcance (0 días, envase caducado). El aviso de 3 días tendrá mayor prioridad que los anteriores.
- **RQF-013 · Alertas de stock bajo**: El sistema deberá avisar al podólogo cuando la suma de las existencias de los productos de un grupo funcional baje de su stock mínimo.
- **RQF-014 · Registro de proveedores**: El sistema deberá permitir registrar proveedores con su nombre, correo, teléfono y URL.
- **RQF-015 · Producto preferido**: El sistema deberá permitir elegir, para cada grupo funcional, un producto preferido.
- **RQF-016 · Compra sugerida a petición**: El sistema deberá generar, cuando el podólogo lo solicite, un pedido sugerido con los productos de los grupos funcionales con stock bajo y los productos con envases de caducidad próxima. Tendrá en cuenta el producto preferido de cada grupo funcional, el pedido mínimo de cada proveedor, el precio total y el número de proveedores.
- **RQF-017 · Revisión de la sugerencia**: El sistema deberá permitir al podólogo revisar y modificar la compra sugerida antes de aceptarla. La sugerencia nunca se impone.
- **RQF-018 · Sugerencia a partir de alertas**: El sistema deberá ofrecer generar una compra sugerida a partir de una alerta de caducidad o de stock bajo.
- **RQF-019 · Productos habituales por marca**: Al seleccionar una marca, el sistema deberá mostrar los productos de esa marca, con su grupo funcional y sus existencias.
- **RQF-020 · Historial de pedidos**: El sistema deberá registrar los pedidos de forma centralizada y permitir consultar su historial.
- **RQF-021 · Restricciones de conservación**: El sistema deberá permitir registrar una temperatura máxima para cada producto y mostrarlas al consultarlo.
- **RQF-022 · Gestión de grupos funcionales**: El sistema deberá permitir crear, renombrar y eliminar grupos funcionales y trasladar productos entre ellos. Cada producto pertenece siempre a un único grupo funcional (CU-015).

## Requisitos no funcionales

- **RQNF-001 · Fiabilidad de las alertas escalonadas**: El sistema debe ser infalible a la hora de calcular las fechas límite de uso y de avisar al usuario de manera periódica: a 30, 15 y 3 días de la fecha límite de uso de cada envase, y el día en que se alcanza (0 días, envase caducado).
- **RQNF-002 · Integridad de datos críticos**: La base de datos debe almacenar de forma segura y sin pérdida de información todos los datos sensibles del inventario. Esto incluye la correcta preservación de la temperatura máxima de conservación registrada para cada producto.
- **RQNF-003 · Interfaz intuitiva**: El sistema debe contar con una interfaz que agilice su uso y que sea fácil de entender.
- **RQNF-004 · Automatización**: El sistema debe realizar una monitorización del inventario de manera independiente sin involucrar ninguna acción del usuario.
- **RQNF-005 · Rendimiento optimizado**: El sistema debe ser capaz de ejecutarse en dispositivos de gama baja sin afectar su rendimiento en la medida de lo posible.
- **RQNF-006 · Eficiencia del Algoritmo de Compra Inteligente**: El sistema debe calcular las sugerencias de compra en un tiempo de respuesta razonable.
- **RQNF-007 · Conexiones externas**: El sistema deber ser capaz de conectarse a redes Wi-Fi, además de poder leer códigos QR.
- **RQNF-008 · Disponibilidad para inspecciones legales**: El sistema debe garantizar que el registro de control de caducidades esté siempre disponible y actualizado en tiempo real. Esto es indispensable para cumplir con las exigencias sanitarias de la Consejería de Salud (CS).

## Restricciones técnicas

- **REST-002 · Compra no automatizada**: El sistema solo sugerirá carritos de compra. La aprobación y el envío del pedido los realizará siempre el podólogo por los canales actuales. No se realizarán compras automáticas.
- **REST-003 · Consulta externa en tiempo real sin almacenamiento de catálogos**: El sistema no almacenará de forma persistente los catálogos, precios ni umbrales de pedido mínimo de los proveedores. En el sistema únicamente se registrarán los datos básicos de contacto y la dirección URL de cada proveedor, realizándose la consulta de disponibilidad, precios y condiciones de envío en tiempo real en el momento de generar una compra sugerida.
- **REST-004 · Alertas automáticas sin intervención del usuario**: Las alertas de caducidad y stock mínimo se generarán de forma automática y periódica, sin que el podólogo tenga que revisar el inventario. El canal de entrega está pendiente de acordar con el cliente.
- **REST-005 · Recuento de existencias por unidades**: El sistema llevará el recuento de existencias del material fungible por unidades, de modo que se conozca en todo momento cuántas unidades quedan de cada producto y pueda compararse con su stock mínimo.
- **REST-006 · Retirada por envase completo**: La fecha de caducidad del material fungible corresponde al envase completo, por lo que la retirada se registrará por envase y no unidad a unidad. La baja del envase se registrará cuando este se agote o caduque.
- **REST-007 · Una fecha de caducidad por lote**: Un mismo producto puede tener existencias de varios lotes con fechas de caducidad distintas. El sistema deberá registrar y controlar cada lote por separado.
- **REST-008 · Alertas escalonadas con plazos fijados por el cliente**: Los avisos de caducidad seguirán la secuencia pedida por el cliente: 30, 15 y 3 días antes de la fecha límite de uso, y aviso de envase caducado al alcanzarla (0 días) si no se ha retirado. Si un envase alcanza varios umbrales a la vez, solo se avisa del más próximo a la fecha límite de uso.
- **REST-009 · Temperatura máxima como única restricción de conservación**: La única condición de conservación que registra el sistema es la temperatura máxima de conservación de cada producto, que es opcional (RQF-021). No se registra una restricción especial genérica.
- **REST-010 · Productos agrupados por grupo funcional**: Los productos que cumplen la misma función clínica se agruparán en un grupo funcional. El sistema deberá permitir asociar cada producto a su grupo funcional y elegir el producto preferido de cada grupo, y con él su marca preferente, que se respetará al sugerir compras (REGN-006). No existe un proveedor preferente: el proveedor de cada producto se elige por precio y disponibilidad según la página web de cada proveedor (RINT-004).

## Requisitos de integración

- **RINT-001 · Integración con servicio de correo electrónico (Notificaciones externas)**: El sistema deberá integrarse con un servidor o protocolo de correo electrónico para el envío automático de las alertas escalonadas de caducidad (a 30, 15, 3 y 0 días de la fecha límite de uso) y las alertas de rotura de stock mínimo al correo electrónico del podólogo.
- **RINT-002 · Integración con dispositivos de lectura de códigos QR / Cámara** *(fuera del MVP)*: El sistema deberá integrarse con periféricos de entrada de vídeo o escáneres ópticos (lector de códigos mediante USB/Wi-Fi local o cámara de dispositivo móvil/portátil) para capturar y decodificar códigos QR durante el alta y registro de entrada de envases.
- **RINT-003 · Integración con el subsistema de impresión y exportación documental** *(fuera del MVP)*: El sistema deberá integrarse con los servicios de impresión del sistema operativo y generación de archivos (PDF/hoja de cálculo) para permitir exportar o imprimir en cualquier momento el registro actualizado de control de caducidades exigido en las inspecciones de la Consejería de Salud, así como los resúmenes de compra sugerida para que el podólogo los envíe a sus comerciales por WhatsApp o correo.
- **RINT-004 · Consulta en tiempo real a catálogos de proveedores**: El sistema deberá integrarse con las plataformas web de los proveedores (a través de sus direcciones URL o interfaces API registradas) para consultar en tiempo real la disponibilidad y el precio de los productos necesarios en el momento de calcular una compra sugerida, sin almacenar previamente sus catálogos en la base de datos.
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
- **Grupo funcional**: onjunto de productos equivalentes por su función, que pueden ofrecerse en distintas marcas y proveedores.
- **Inspección sanitaria**: visita de la administración sanitaria a un centro para comprobar que cumple los requisitos exigidos, con motivo de su autorización, de su renovación o sin previo aviso.
- **Instrumental reutilizable**: herramientas que no se desechan tras su uso, sino que se limpian y esterilizan para volver a utilizarse, como mangos de bisturí, alicates o tijeras.
- **Inventario**: conjunto de productos de los que dispone el centro, junto con sus existencias.
- **Lote**: conjunto de envases de un producto fabricados en las mismas condiciones, que comparten fecha de caducidad.
- **Marca**: nombre comercial bajo el que un fabricante comercializa un producto.
- **Marca preferente**: marca que el profesional elige siempre para un producto determinado, aunque otras marcas del mismo grupo funcional también lo ofrezcan. El sistema la respeta como restricción al sugerir compras.
- **Material fungible**: material de un solo uso que se consume o desecha tras utilizarse, como guantes, gasas o vendas.
- **Medicamento**: sustancia con propiedades para prevenir o tratar enfermedades, sujeta a la regulación farmacéutica.
- **Pedido**: solicitud de compra de uno o varios productos a un proveedor.
- **Pedido mínimo**: importe a partir del cual un proveedor no cobra gastos de envío.
- **Periodo de validez tras la apertura**: tiempo durante el cual un producto puede usarse desde que se abre su envase, independientemente de su fecha de caducidad.
- **Podología**: rama de las ciencias de la salud que estudia, diagnostica y trata las afecciones y deformidades del pie.
- **Podólogo**: profesional sanitario con titulación universitaria en podología.
- **Producto termolábil**: producto que se altera con la temperatura y necesita mantener la cadena de frío.
- **Proveedor**: empresa que suministra productos a la consulta, como una casa comercial o una farmacia.
- **Registro de control de caducidad**: documento en el que el centro anota las fechas de caducidad de sus productos, exigible durante una inspección sanitaria.
- **Retirada**: salida de un producto de las existencias por haber caducado, haberse deteriorado o haber superado su periodo de validez tras la apertura.
- **Rotación**: frecuencia con la que un producto se consume y se repone. Un producto de baja rotación se consume con poca frecuencia.
- **Rotura de stock**: situación en la que un producto se agota sin haberse repuesto.
- **Salida**: movimiento que reduce las existencias de un producto, por consumo o por retirada.
- **Temperatura máxima de conservación**: temperatura que un producto no debe superar para conservar sus propiedades, aunque no requiera refrigeración.
