# Documento de Análisis (instantánea de PROTEUS)

> Generado por `scripts/exportar_proteus.py` el 26/11/2026.
> **No editar a mano.** Las figuras (diagramas y esquemas) están en PROTEUS;
> el diseño final, en Figma (ver `docs/ui.md`).

## Introducción

### Alcance del proyecto

Los problemas a solucionar son fácilmente extrapolables a otros negocios tanto del sector como que compartan características parecidas en cuanto a organización y gestión. Cualquier negocio con la necesidad de gestionar su inventario de la manera más automatizada posible, sobre todo si necesita vigilar las fechas de caducidad, o aquellos negocios también busquen optimizar sus encargos a proveedores. Ejemplos perfectos de posibles clientes futuros son cualquier otra clínica pequeña (1-5 personas) del mismo sector, como una clínica dental o una clínica estética

### Objetivos del proyecto

Control de caducidades: Implementar un registro de productos que controle tanto la fecha de caducidad como el tiempo de vida útil una vez abierto
Sistema de Alertas: Sistema de notificaciones automáticas que avise al usuario sobre productos próximos a caducar
Gestión de Stock: Controlar las existencias de los productos y notificar de cuando queden pocos
Optimización de pedidos: Crear un algoritmo que sugiera automáticamente carritos de compra con los productos cuyo stock sea bajo o estén a punto de caducar, teniendo en cuenta los importes mínimos exigidos por los proveedores, las preferencias de nuestro cliente y siempre buscando la opcion mas economica
Gestión de Restricciones especiales: Poder gestionar ciertos productos por alguna cualidad especial y vital para su conservación, como la temperatura que debe mantener.

Este proyecto trata de resolver los problemas de nuestro cliente Rafael, un podólogo el cual posee su propia clínica podológica de manera autónoma. Durante las primeras tomas de contacto nos transmitió sus principales problemas en cuanto a administración de su negocio, y a pesar de ya disponer de un sistema informático diseñado para su trabajo, carece de varias características importantes para realizar su trabajo con normalidad. Su método de gestión de inventario no tenía manera de revisar las fechas de caducidad, el proceso para comprar material era completamente manual.

## Arquitectura lógica del sistema

### Diagramas de la arquitectura del sistema

*[Figura en PROTEUS: Diagrama de la arquitectura del sistema — `Arquitectura.drawio.png`]*

### Descripción de la arquitectura del sistema

**Capa de Presentación**

En esta encontramos la Interfaz de Usuario, por la cual nuestro cliente interactua con el sistema. Todas las operaciones del usuario son concentradas en este punto y dirigidas a la siguiente capa. Además, aqui se muestran las consultas, avisos y propuesas de pedido mediante una interfaz intuitiva y fácil de entender

**Capa de Lógica de Negocio**

Se organiza en cinco módulos funcionales alineados con los subsistemas del proyecto:
- Productos: Gestiona el catálogo agrupado por grupos funcionales, marcas, lotes con sus fechas de caducidad, el cálculo de la fecha límite de uso y las restricciones de conservación como la temperatura máxima.
-Stock: Controla las existencias en unidades a partir de las entradas de pedidos y las retiradas por envase, además de gestionar los umbrales de stock mínimo por grupo funcional
-Proveedores: Administra la información de las casas comerciales y farmacias habituales
-Pedidos: Implementa el algoritmo de compra sugerida, teniendo en cuenta los productos con stock bajo, las marcas preferentes y los pedidos mínimos para proponer carritos óptimos que el cliente revisa y aprueba manualmente.
Alertas: Ejecuta la supervisión priódica del inventario para detectar y notificar tanto los productos que crucen el umbral de stock mínimo como los avisos escalonados de caducidad.

**Capa de persistencia**

Recibe las operaciones de lectura y escritura desde la capa logica de negocio para almacenar las entidades principales del domino.

**Integraciones Externas**

Agrupa los servicios y dispositivos externos con los que interactúa la capa lógica de negocio:
- Lector QR: Conectado con el módulo de Stock, permite capturar códigos QR para extraer automáticamente el lote, la fecha de caducidad y la cantidad durante el registro de entrada de envases.
- Catálogos Web: Conectado al módulo de Pedidos, permite consultar en tiempo real la disponibilidad y los precios en las páginas web de los proveedores registrados en el momento de calcular una compra sugerida.

## Modelo de clases del sistema

### Diagramas de clases del sistema

*[Figura en PROTEUS: Diagrama de clases del sistema — `Modelado conceptual-diagrama de clases.drawio.svg`]*

### Descripción de las clases del sistema

Este apartado describe cada una de las clases del diagrama del apartado 3.1: su propósito, sus atributos, sus operaciones y sus asociaciones con otras clases. Se indican también las reglas de negocio del catálogo de requisitos que afectan a cada clase.

Las multiplicidades de las asociaciones se leen en el orden «clase descrita – clase relacionada»: por ejemplo, «1 – *» significa que una instancia de la clase descrita se relaciona con muchas de la clase relacionada.

**Usuario**

Persona que utiliza el sistema. En la primera iteración es únicamente el podólogo, que revisa y acepta las compras sugeridas y recibe los avisos de caducidad por correo electrónico.

Atributos:
-String nombre: nombre completo del usuario. 
-String correo: correo electrónico al que se envían las alertas. 
-String direccion: dirección de la clínica. 
-String codigoPostal: código postal de la clínica. 
-String telefono: teléfono de contacto. 

Operaciones: la clase no tiene operaciones propias. 

Asociaciones:
revisa y acepta, con Pedido (1 – *): un usuario revisa y acepta muchos pedidos. Cada pedido es aceptado por un único usuario. 

Reglas relacionadas: REGN-008 (la sugerencia nunca se impone: el usuario siempre revisa y acepta).

**Proveedor**

Empresa que suministra productos a la clínica, como una casa comercial o una farmacia. Cada pedido se dirige a un único proveedor. 

Atributos:
-String nombre: nombre del proveedor. 
-String correo: correo electrónico de contacto o de pedidos. 
-String telefono: teléfono de contacto. 
-String url: dirección web o API del proveedor. 

Operaciones: la clase no tiene operaciones propias. 

Asociaciones:
dirigido a, con Pedido (1 – *): un proveedor recibe muchos pedidos. Cada pedido se dirige a un único proveedor. 

Reglas relacionadas: REGN-007 (pedido mínimo para no pagar gastos de envío).

**Pedido**

Solicitud de compra de uno o varios productos a un único proveedor. Se registra cuando el podólogo acepta la compra sugerida. Los pedidos con la misma fechaRealizacion forman una misma compra (REGN-017). 

Atributos:
-String identificador: código único del pedido (por ejemplo, P-0042). 
-Date fechaRealizacion: fecha en que se acepta el pedido. Es común a todos los pedidos de una misma compra. 
-double gastosEnvio: importe de los gastos de envío. Es 0 si se alcanza el pedido mínimo del proveedor. 
-Date fechaEntrega: fecha de recepción del pedido. Está vacía mientras el pedido está pendiente de recibir. 

Operaciones:
+getImporte() double: devuelve el importe = suma de (cantidad x precioUnitario) de sus líneas. 
+getImporteTotal() double: devuelve el importeTotal = importe + gastosEnvio. 

Asociaciones:
revisa y acepta, con Usuario (* – 1): cada pedido es aceptado por un único usuario. 
dirigido a, con Proveedor (* – 1): cada pedido se dirige a un único proveedor. 
incluye, con LineaPedido (1 – 1..*): composición. Un pedido incluye una o más líneas y estas no existen sin él. 

Reglas relacionadas: REGN-015 (momento del registro) y REGN-017 (los pedidos con la misma fechaRealizacion forman una compra). 

**LineaPedido**

Producto solicitado dentro de un pedido, con la cantidad de envases y el precio por envase congelado en el momento de aceptar el pedido.

Atributos:
-int cantidad: número de envases pedidos. 
-double precioUnitario: precio por envase en el momento del pedido. 

Operaciones:
+getSubtotal() double: devuelve cantidad × precioUnitario. 

Asociaciones:
incluye, con Pedido (1..* – 1): cada línea pertenece a un único pedido. 
se pide en, con Producto (* – 1): cada línea corresponde a un único producto. Un producto puede aparecer en muchas líneas. 
recibido en, con Lote (0..1 – *): los lotes que llegan por esta línea. Un lote puede no tener línea si la entrada se registra sin pedido. 

Reglas relacionadas: REGN-016 (el producto de cada lote recibido debe coincidir con el de su línea). 

**Producto**

Artículo concreto que la clínica usa y compra, por ejemplo «Hoja de bisturí nº 15 de Swann-Morton». Se controla por envase y pertenece a un único grupo funcional. 

Atributos:
-String nombre: nombre del producto. 
-int unidadesPorEnvase: número de unidades que contiene cada envase. 
-int periodoValidezTrasApertura: meses de validez desde que se abre el envase. Solo aplica a envases multidosis. 
-double temperaturaMaxima: temperatura máxima de conservación en °C (es opcional). 

Operaciones:
+getExistencias() int: devuelve las existencias en unidades (envases en stock × unidadesPorEnvase), cumpliendo la restricción existencias = entradas - salidas, nunca negativas (REGN-010). 

Asociaciones:
fabrica, con Marca (* – 1): cada producto es de una única marca. 
agrupa, con GrupoFuncional (1..* – 1): cada producto pertenece a un único grupo funcional. 
preferido, con GrupoFuncional (0..1 – 0..1): el producto puede ser el preferido de su grupo. 
tiene, con Lote (1 – *): un producto tiene varios lotes, con fechas de caducidad distintas. 
se pide en, con LineaPedido (1 – *): un producto puede aparecer en muchas líneas de pedido. 

Reglas relacionadas: REGN-010 (existencias = entradas - salidas, nunca negativas) y REGN-011 (trazabilidad por lote). 

**GrupoFuncional**

Conjunto de productos que cumplen exactamente la misma función en la clínica, aunque sean de marcas distintas. Es la unidad sobre la que se fija el stock mínimo y se elige el producto preferido. 

Atributos:
-String nombre: nombre del grupo (por ejemplo, «Antiséptico»). 
-int stockMinimo: cantidad mínima de unidades del grupo. Por debajo de ella el sistema avisa. 

Operaciones: la clase no tiene operaciones propias. 

Asociaciones:
agrupa, con Producto (1 – 1..*): un grupo contiene uno o más productos. 
preferido, con Producto (0..1 – 0..1): un grupo puede tener un producto preferido, que debe ser uno de sus productos. 

Reglas relacionadas: REGN-006 (producto preferido) y REGN-014 (stock mínimo por grupo: se avisa cuando la suma de las existencias de sus productos baja del mínimo).

**Marca**

Nombre comercial bajo el que un fabricante comercializa un producto.

Atributos:
-String nombre: nombre de la marca. 

Operaciones: la clase no tiene operaciones propias. 

Asociaciones:
fabrica, con Producto (1 – *): una marca fabrica muchos productos. 

**Lote**

Conjunto de envases de un producto fabricados en las mismas condiciones, que comparten fecha de caducidad. Se registra cuando llega el pedido.

Atributos:
-String numero: número de lote impreso en el envase. 
-Date fechaCaducidad: fecha de caducidad común a todos los envases del lote. 

Operaciones: la clase no tiene operaciones propias. 

Asociaciones:
tiene, con Producto (* – 1): cada lote pertenece a un único producto. 
contiene, con Envase (1 – 1..*): un lote contiene uno o más envases. 
recibido en, con LineaPedido (* – 0..1): línea de pedido por la que llegó el lote (es opcional), cumpliendo que el producto de cada lote recibido debe coincidir con el de su línea. 

Reglas relacionadas: REGN-002 (caducidad por envase), REGN-011 (trazabilidad por lote) y REGN-016 (el producto de cada lote recibido debe coincidir con el de su línea). 

**Envase**

Recipiente o caja en que se adquiere y se controla un producto. Es la unidad de control de la caducidad.

Atributos:
-EstadoEnvase estado: situación del envase, en stock o fuera de stock. 
-Date fechaApertura: fecha en que se abrió el envase. Vacía si no se ha abierto. 
-Date fechaRetirada: fecha en que el envase salió del stock. Vacía mientras está en stock. 
-MotivoRetirada motivoRetirada: causa de la retirada. Vacía mientras está en stock. 

Operaciones:
+abrir() void: registra la fecha de apertura del envase. 
+retirar(motivo) void: pasa el envase a fuera de stock y registra la fecha y el motivo de retirada. 
+getFechaLimiteUso() Date: devuelve la fecha límite según la regla fechaLimiteUso = la más próxima entre fechaCaducidad del lote y fechaApertura + periodoValidezTrasApertura (REGN-001). 

Asociaciones:
contiene, con Lote (1..* – 1): cada envase pertenece a un único lote. 

Reglas relacionadas: REGN-001 (cálculo de fechaLimiteUso), REGN-004 (estados del envase) y REGN-005 (prohibición de uso). 

**Enumeraciones**

Tipos con un conjunto cerrado de valores, usados como atributos de la clase Envase. 

<<enumeration>> Estado (referenciado como tipo EstadoEnvase en el atributo estado de la clase Envase): 
enStock: el envase forma parte de las existencias. 
fueraDeStock: el envase ya no forma parte de las existencias. 

<<enumeration>> MotivoRetirada: 
caducado: se ha superado su fecha límite de uso, por caducidad del lote o por fin de la validez tras la apertura. 
agotado: se ha consumido por completo. 
deterioro: se ha estropeado antes de caducar.

### Diagramas de estado de las clases del sistema

En el dominio de la clínica, tres clases cumplen la condición para poder crear un diagrama de estado a partir de ellos: Envase, Pedido y Producto. En los tres diagramas, los estados se han nombrado con participios o adjetivos que describen una situación relevante del objeto, las transiciones se etiquetan con el evento que las provoca, la condición que debe cumplirse y la acción que se ejecuta, y los estados finales indican que el objeto ya no puede evolucionar.

*[Figura en PROTEUS: Diagrama de envase — `Diagramadeestado1.drawio.svg`]*

El control de caducidades es la necesidad principal del cliente. Como el material se controla por envase y no por unidad, cada envase evoluciona de forma independiente. Cada transición ejecuta el aviso correspondiente: un primer aviso a un mes, un segundo a los quince días y una alerta límite al llegar la fecha. Se permiten saltos directos entre estados de vigencia, porque un envase puede darse de alta cuando ya está próximo a caducar o porque la apertura puede adelantar su fecha límite de uso. Un envase caducado sigue formando parte de las existencias hasta que se retira, por lo que la retirada se modela como una transición que sale del estado compuesto completo y vale desde cualquier subestado. De este modo, el diagrama permite distinguir un envase caducado pendiente de retirar de otro ya retirado, que es justo la información que necesita el registro de control de caducidad.

*[Figura en PROTEUS: Diagrama de estado de pedido — `diagramaPedido.drawio.svg`]*

El pedido no se crea desde cero por el usuario: el sistema lo propone y el profesional decide. Esta forma de trabajar condiciona el ciclo de vida, por lo que el pedido nace en el estado Sugerido, creado por la operación de sugerencia. En ese estado el profesional puede modificar las líneas del pedido, añadiendo o eliminando elementos de la lista, lo que se representa con una transición sobre el propio estado. Desde ahí puede rechazar la sugerencia, que pasa a Descartado, o aceptarla, con lo que se registra la fecha de realización y el pedido pasa a PendienteDeRecibir. Desde este último estado el pedido se recibe, registrando la fecha de entrega, o se cancela.

*[Figura en PROTEUS: Diagrama de estado de producto — `diagramaProducto.drawio.svg`]*

El sistema debe controlar las existencias de cada producto, avisar cuando quedan pocas y evitar la rotura de stock. Para ello se distinguen tres situaciones según la relación entre las existencias y el stock mínimo: SinStock, cuando no hay existencias; StockBajo, cuando hay existencias pero no superan el mínimo; y ConStock, cuando las superan. Los cambios de estado producen los avisos del sistema: el aviso de stock bajo al descender del umbral y la rotura de stock al agotarse. Además, estas situaciones son el disparador de la sugerencia de pedidos, lo que conecta este diagrama con el de Pedido. Dado que el material se controla por envase, las existencias se calculan a partir de los envases en stock: el registro de un envase supone una entrada y su retirada, una salida.

## Modelo de casos de uso del sistema

### Diagramas de secuencia del sistema

### Descripción de los diagramas de secuencia del sistema

## Interfaz de usuario del sistema

### Diagramas de navegación del sistema

*[Figura en PROTEUS: Diagrama de navegación del sistema — `diagrama_navegacion.svg`]*

### Esquemas de la interfaz de usuario del sistema

*[Figura en PROTEUS: Pantalla 01 · Inicio — `pantalla_01_inicio.svg`]*

*[Figura en PROTEUS: Pantalla 02 · Inventario — `pantalla_02_inventario.svg`]*

*[Figura en PROTEUS: Pantalla 03 · Ficha de producto — `pantalla_03_ficha_de_producto.svg`]*

*[Figura en PROTEUS: Pantalla 04 · Registrar entrada — `pantalla_04_registrar_entrada.svg`]*

*[Figura en PROTEUS: Pantalla 05 · Caducidades — `pantalla_05_caducidades.svg`]*

*[Figura en PROTEUS: Pantalla 06 · Compra sugerida — `pantalla_06_compra_sugerida.svg`]*

*[Figura en PROTEUS: Pantalla 07 · Pedidos — `pantalla_07_pedidos.svg`]*

*[Figura en PROTEUS: Pantalla 08 · Proveedores — `pantalla_08_proveedores.svg`]*

*[Figura en PROTEUS: Pantalla 09 · Catálogo — `pantalla_09_catalogo.svg`]*

*[Figura en PROTEUS: Pantalla 10 · Perfil — `pantalla_10_perfil.svg`]*

*[Figura en PROTEUS: Pantalla 11 · Grupo funcional — `pantalla_11_grupo_funcional.svg`]*

### Descripción de la interfaz de usuario del sistema

La interfaz es una aplicación web de escritorio con 11 pantallas y un único usuario, el podólogo (ACT-001). Cada pantalla se corresponde con un esquema del apartado 5.2 y con un nodo del diagrama de navegación del apartado 5.1.

#### Elementos comunes

- **Menú lateral.** Está siempre visible a la izquierda. Muestra el nombre de la clínica y da acceso a Inicio, Inventario, Registrar entrada, Caducidades, Compra sugerida, Pedidos, Proveedores, Catálogo y Perfil. La opción de la pantalla actual aparece resaltada. Abajo figuran el nombre y el rol del usuario.
- **Cabecera.** Cada pantalla tiene un título, una línea de contexto debajo (fecha, número de elementos o ruta de navegación) y, a la derecha, los botones de sus acciones principales. La acción más importante va en botón azul relleno; las secundarias, en botón blanco con borde.
- **Etiquetas de estado.** El estado de un envase o de un grupo se indica con una etiqueta de color: rojo para *Caducado* o caducidad muy próxima (3 días o menos), ámbar para *15 días*, *27 días* o *Stock bajo*, verde para *Correcto* o *En stock* y gris para *Sin existencias* o *Fuera de stock*.
- **Enlaces de acción.** Las acciones sobre una fila de una tabla son enlaces de texto: azules para las acciones normales (*Ver ficha*, *Abrir*, *Sugerir compra*) y rojos para las que retiran o eliminan algo (*Retirar*, *Quitar del grupo*).
- **Unidades.** Las existencias se muestran en unidades sueltas y, entre paréntesis o tras un punto, en envases (REGN-010). Los importes van en euros con dos decimales y las fechas en formato dd/mm/aaaa.

#### Descripción de las pantallas

Para cada pantalla se indica su propósito, los casos de uso que cubre, la información que muestra, las acciones que ofrece y los avisos que presenta.

##### 01 · Inicio

Es la pantalla de entrada: resume lo que necesita la atención del podólogo ese día.

- **Casos de uso:** CU-005, CU-006 y CU-007 (muestra sus resultados); punto de partida de CU-001, CU-004 y CU-009.
- **Contenido:**
  - Cuatro indicadores: envases caducados, envases que caducan en 30 días, grupos con stock bajo y pedidos pendientes de recibir.
  - *Alertas*: lista de envases caducados, envases próximos a caducar y grupos con stock bajo. Cada alerta muestra su etiqueta de estado, el producto o grupo, el lote y la fecha límite de uso o las unidades frente al mínimo.
  - *Pedidos pendientes*: cada pedido sin recibir con su proveedor, fecha de realización, número de líneas e importe.
  - *Avisos por correo*: la dirección a la que se envían las alertas, los plazos (30, 15, 3 y 0 días) y la hora del último envío.
- **Acciones:** *Generar compra sugerida* abre la pantalla 06. En cada alerta, *Sugerir compra* abre la pantalla 06 a partir de esa alerta y *Retirar envase* abre el diálogo de retirada. *Registrar entrada* abre la pantalla 04 con el pedido seleccionado.

##### 02 · Inventario

Muestra todas las existencias agrupadas por grupo funcional.

- **Casos de uso:** CU-002; punto de partida de CU-010.
- **Contenido:** una tabla con una fila por grupo funcional (existencias del grupo frente a su stock mínimo y estado) y, debajo, una fila por producto con su marca, existencias en unidades y envases, próxima fecha límite de uso y estado. El producto preferido del grupo lleva la etiqueta *Preferido*, y si el producto tiene temperatura máxima se muestra junto al nombre.
- **Filtros:** búsqueda por nombre de producto, marca y estado.
- **Acciones:** al pulsar un producto se abre su ficha (pantalla 03) y al pulsar un grupo, la pantalla del grupo (11). *Nuevo producto* abre el formulario de alta.

##### 03 · Ficha de producto

Reúne todos los datos de un producto, sus lotes y envases, y los pedidos en los que ha llegado.

- **Casos de uso:** CU-002, CU-003 y CU-004; punto de partida de CU-016 y CU-017.
- **Contenido:**
  - Cabecera con el nombre y una miga de pan (*Inventario › grupo*) para volver.
  - Datos del producto: marca, grupo funcional, unidades por envase, existencias, validez tras la apertura y temperatura máxima.
  - *Lotes y envases*: un bloque por lote con su caducidad y el pedido por el que llegó. Dentro, cada envase con su estado, fecha de apertura, fecha límite de uso y fecha y motivo de retirada.
  - *Pedidos en los que aparece*: pedido, proveedor, cantidad, precio por envase y fecha de entrega.
- **Acciones:** *Editar producto* abre el formulario de modificación. En cada envase en stock, *Abrir* registra la apertura (solo si aún no está abierto) y *Retirar* registra la retirada.
- **Avisos:** si se abre un envase teniendo otro abierto del mismo producto, el sistema lo advierte (REGN-013).
- **Pendiente:** falta el botón *Eliminar producto* (CU-017).

##### 04 · Registrar entrada

Permite recibir un pedido y dar de alta sus lotes y envases.

- **Casos de uso:** CU-001.
- **Campos:** pedido pendiente (desplegable) y fecha de entrega (por defecto, hoy). Por cada línea del pedido: número de lote, fecha de caducidad y número de envases. Una línea puede recibirse en varios lotes con *Añadir otro lote a esta línea*, y un lote se elimina con *Quitar*.
- **Contenido:** cada línea muestra el producto, los envases pedidos, el precio por envase y cuántos se han recibido (*5 de 5 envases*, *Sin recibir*).
- **Acciones:** *Confirmar recepción* registra los lotes y envases. *Entrada sin pedido* permite registrar productos que no llegan por un pedido y *Escanear QR* rellena los datos del lote desde su código (REGN-009).
- **Avisos:** antes de confirmar, un resumen indica cuántos envases y lotes se darán de alta y avisa de que las líneas sin recibir quedarán pendientes en el pedido.

##### 05 · Caducidades

Es el registro de control de caducidad que la clínica debe poder mostrar en una inspección (REGN-003).

- **Casos de uso:** CU-005 y CU-006; punto de partida de CU-004.
- **Filtros:** tres pestañas (*Caducados y próximos*, *Solo caducados* y *Todos en stock*), cada una con su número de envases, y búsqueda por producto o lote.
- **Contenido:** una tabla de envases ordenada de fecha límite de uso más próxima a más lejana (RQF-009), con producto, lote, caducidad del lote, fecha de apertura, fecha límite de uso y plazo restante.
- **Acciones:** *Retirar* en los envases caducados y *Ver ficha* en el resto.
- **Ayuda:** una nota explica cómo se calcula la fecha límite de uso (REGN-001) y qué supone retirar un envase.

##### 06 · Compra sugerida

Muestra la compra que propone el sistema y permite revisarla antes de aceptarla.

- **Casos de uso:** CU-009 y CU-014.
- **Contenido:**
  - Debajo del título, de qué sale la sugerencia (grupos con stock bajo y envases caducados o próximos a caducar).
  - Un bloque por proveedor con su importe total y una barra de progreso hacia su pedido mínimo: verde si lo alcanza y ámbar si no.
  - En cada bloque, las líneas con producto, motivo (etiqueta de estado), envases, precio por envase y subtotal, y debajo los gastos de envío y el total del pedido. Si una línea sustituye al producto preferido de su grupo, lo indica (REGN-006).
  - Un bloque *No disponibles para la compra* con los grupos o productos que no tienen precio en ningún proveedor y el motivo; no entran en ningún pedido (REGN-018).
  - Al pie, el número de pedidos y el total de la compra.
- **Campos editables:** solo el número de envases de cada línea. Los precios, el pedido mínimo y los gastos de envío se leen de la página web de cada proveedor y no se editan (REST-003).
- **Acciones:** *Recalcular* vuelve a generar la sugerencia. *Mover esta línea a…* pasa una línea a otro proveedor que tenga el producto, con el precio que publica ese proveedor. *Quitar* elimina una línea. *Aceptar compra* registra los pedidos.
- **Avisos:** si un pedido no llega al mínimo, se indica cuánto falta y que se cobrarán gastos de envío (REGN-007). Junto al botón se recuerda que nada se compra sin confirmación (REGN-008) y que todos los pedidos compartirán fecha de realización (REGN-017).

##### 07 · Pedidos

Es el historial de pedidos, agrupado por compra.

- **Casos de uso:** CU-013.
- **Filtros:** búsqueda por pedido, producto o proveedor y filtro por estado.
- **Contenido:** los pedidos se agrupan bajo la compra a la que pertenecen, identificada por su fecha de realización (REGN-017). Cada pedido muestra su número, proveedor, importe, gastos de envío, importe total y estado de entrega (*Pendiente de recibir* o *Entregado* con su fecha). Debajo de un pedido pueden verse sus líneas: producto, envases × precio, subtotal y si se han recibido.
- **Ayuda:** una nota recuerda que un pedido queda pendiente mientras no tenga fecha de entrega (REGN-015).

##### 08 · Proveedores

Muestra los proveedores registrados y la ficha del que se selecciona.

- **Casos de uso:** CU-012 y CU-018.
- **Contenido:**
  - A la izquierda, la lista de proveedores.
  - A la derecha, la ficha del proveedor seleccionado: correo, teléfono y URL de su página web.
  - *Pedidos*: los pedidos hechos a ese proveedor con su fecha, importe total y estado.
  - *Productos comprados*: el último precio por envase pagado por cada producto y el pedido en que se pagó.
- **Acciones:** *Nuevo proveedor* abre el formulario de alta y *Editar* el de modificación.
- **Ayuda:** una nota al pie indica que los precios actuales, el pedido mínimo y los gastos de envío no se registran: se leen de la página web del proveedor al generar una compra sugerida (CU-009, RINT-004, REST-003).

##### 09 · Catálogo

Permite organizar los grupos funcionales y consultar los productos por marca.

- **Casos de uso:** CU-008, CU-011 y CU-015.
- **Contenido:**
  - *Grupos funcionales*: una tabla con cada grupo, su número de productos, existencias, stock mínimo, producto preferido y estado.
  - *Marcas*: una fila de botones con las marcas registradas. Al pulsar una se muestran sus productos con su grupo funcional y existencias (RQF-019).
- **Campos editables:** en la tabla de grupos se puede cambiar directamente el stock mínimo (CU-011) y elegir el producto preferido entre los productos del grupo (CU-008), o dejar el grupo sin preferido.
- **Acciones:** al pulsar un grupo se abre su pantalla (11). *Nuevo grupo* y *Nueva marca* abren sus formularios.
- **Ayuda:** una nota explica que el producto preferido solo puede elegirse entre los del propio grupo y que la compra sugerida lo usa siempre (REGN-006).

##### 10 · Perfil

Reúne los datos del usuario y el correo al que llegan las alertas.

- **Casos de uso:** ninguno de los definidos; da soporte a CU-005, CU-006 y CU-007, que envían sus avisos a este correo.
- **Campos:** nombre, correo, teléfono, código postal y dirección.
- **Acciones:** *Guardar cambios*.
- **Ayuda:** un recuadro indica que las alertas de caducidad llegan a ese correo a 30, 15 y 3 días de la fecha límite de uso y el día en que se alcanza (RQF-012).

##### 11 · Grupo funcional

Muestra un grupo funcional con sus productos y permite configurarlo.

- **Casos de uso:** CU-008, CU-011 y CU-015.
- **Contenido:**
  - Miga de pan *Catálogo › Grupos funcionales* para volver.
  - *Datos del grupo*: nombre, stock mínimo en unidades y producto preferido, todos editables.
  - *Existencias*: la suma de las existencias del grupo frente a su mínimo, con una barra de progreso y su estado.
  - *Productos del grupo*: cada producto con su marca, unidades por envase, existencias, próxima fecha límite y estado.
- **Acciones:** en cada producto, *Ver ficha*, *Hacer preferido* y *Quitar del grupo*. Debajo de la tabla, un buscador para añadir un producto existente (*Añadir al grupo*) y el enlace *Crear producto nuevo*. En la cabecera, *Añadir producto* y *Eliminar grupo*.
- **Ayuda:** una nota recuerda que cada producto pertenece a un único grupo: al añadirlo aquí sale de su grupo anterior, y si se quita hay que asignarle otro.

#### Diálogos y formularios emergentes

Estos 12 diálogos se abren desde los botones de las pantallas anteriores, pero aún no tienen esquema en el apartado 5.2. Todos se abren sobre la pantalla actual, tienen *Cancelar* (no guarda nada) y un botón de confirmación, y marcan en rojo los campos incorrectos sin cerrarse.

| Diálogo | Se abre desde | Caso de uso | Campos o contenido |
| --- | --- | --- | --- |
| Nuevo producto | 02 Inventario, 11 Grupo | CU-010 | Nombre, marca, grupo funcional, unidades por envase, validez tras la apertura y temperatura máxima |
| Editar producto | 03 Ficha de producto | CU-016 | Los mismos que el alta, rellenos; unidades por envase bloqueadas si hay envases en stock |
| Eliminar producto | 03 Ficha de producto | CU-017 | Confirmación; si tiene historial, ofrece darlo de baja |
| Abrir envase | 03 Ficha de producto | CU-003 | Fecha de apertura (por defecto, hoy) y fecha límite de uso resultante |
| Retirar envase | 01 Inicio, 03 Ficha, 05 Caducidades | CU-004 | Motivo (caducado, deterioro o agotado) y fecha |
| Escanear QR | 04 Registrar entrada | CU-001 | Lectura del código y datos extraídos del lote |
| Entrada sin pedido | 04 Registrar entrada | CU-001 | Producto, lote, caducidad y número de envases |
| Nuevo proveedor | 08 Proveedores | CU-012 | Nombre, correo, teléfono y URL de su página web |
| Editar proveedor | 08 Proveedores | CU-018 | Los mismos que el alta, rellenos |
| Nuevo grupo | 09 Catálogo | CU-015 | Nombre y stock mínimo |
| Nueva marca | 09 Catálogo | CU-019 | Nombre |
| Eliminar grupo | 11 Grupo funcional | CU-015 | Confirmación; si tiene productos, pide trasladarlos antes |

El pedido mínimo, los gastos de envío y los precios de los proveedores no se piden en ningún diálogo: se leen de la página web de cada proveedor (REST-003, RINT-004).

## Interfaz de servicios del sistema

### Diagramas de la interfaz de servicios del sistema

### Descripción de la interfaz de servicios del sistema

### Servicios consumidos por el sistema

## Información sobre trazabilidad
