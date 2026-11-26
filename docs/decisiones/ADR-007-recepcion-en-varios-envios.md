# ADR-007 · Un pedido puede recibirse en varios envíos

- **Estado:** aceptada (2026-11-26). Decidida por el usuario; aplicada en PROTEUS (REGN-015, CU-001,
  modelo de clases, explicación del diagrama de pedido, pantallas 04 y 07, RQI-004, RQI-006).

## Contexto
CU-001 dejaba abierto si un pedido podía llegar en varios envíos. La pantalla 04 decía que las líneas sin
recibir "quedarán pendientes", pero REGN-015 daba el pedido por entregado al registrar la entrada.

## Decisión
- Cada envío se registra con CU-001: sus lotes guardan la **fecha de recepción** (`Lote.fechaRecepcion`)
  y la línea por la que llegan.
- Lo recibido por línea se **calcula**: `LineaPedido.getEnvasesRecibidos()` = suma de los envases de sus
  lotes. No hay atributo nuevo en la línea.
- El pedido sigue **pendiente de recibir** hasta que todas sus líneas están completas o hasta que el
  podólogo lo **cierra como incompleto** (excepción nueva de CU-001). En ese momento se rellena
  `Pedido.fechaEntrega`.
- Estados visibles (pantalla 07): Pendiente de recibir · Recibido parcialmente · Entregado · Cerrado
  incompleto. "Cerrado incompleto" se deduce de tener fecha de entrega y envases sin recibir.

## Consecuencias
- El contrato debe reflejarlo (`ent-02`, `ped-01`); es un cambio humano.
- La figura del diagrama de estados de pedido en PROTEUS es una imagen: la debe actualizar el equipo.
- Figma: la pantalla 04 necesita la acción "Cerrar como incompleto" y la 07 los estados nuevos.
