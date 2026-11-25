# ADR-005 · Inconsistencias de la documentación y resolución provisional

- **Estado:** provisional. **Pendiente de confirmar por el equipo.** Si se cambia algo, se actualiza
  aquí y en PROTEUS.

| # | Inconsistencia | Resolución provisional |
|---|---|---|
| 1 | Plazos de aviso: "un mes, 15 días y al límite" (RQNF-001, REST-007) frente a "30, 15 y 3 días" (RQF-012, RINT-001, pantalla 10) | **30, 15 y 3 días** antes de la fecha límite de uso, que es lo más concreto. El de 3 días tiene la prioridad más alta (RQF-012). |
| 2 | REST-008 pide una restricción especial genérica y distinguir los termolábiles; el modelo de clases solo tiene `temperaturaMaxima` | Solo `temperatura_maxima` opcional (RQF-021). |
| 3 | "Editar proveedor" y "Nueva marca" no tienen caso de uso (lo señala el propio análisis) | Se incluyen: hacen falta para operar (las marcas son obligatorias en el alta de producto y los datos de un proveedor cambian). |
| 4 | REST-009 habla de un "proveedor preferente" por producto que no existe en el modelo de clases | Se usa el proveedor del último pedido de ese producto. |
| 5 | Numeración de reglas: los textos citan RN-xx/RF-xx y PROTEUS usa REGN-0xx/RQF-0xx con desplazamientos | Se usa siempre el código de PROTEUS. Hay una tabla de equivalencias en `docs/requisitos.md`. |
| 6 | El modelo de clases no tiene `Proveedor.pedido_minimo`, pero RQF-014 y la pantalla 08 lo usan | Se añade el atributo. También la tabla `Alerta`, para no repetir avisos (ver `docs/arquitectura.md`). |
