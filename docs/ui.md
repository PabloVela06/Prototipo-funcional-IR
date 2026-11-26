# Interfaz: mapa Figma → pantallas → casos de uso

Figma: **"Clínica Velázquez · Control de caducidades · Iteración 1"**, fileKey `CURjaZNsgftZGGht0cVk8X`
(<https://www.figma.com/design/CURjaZNsgftZGGht0cVk8X>). Descripción funcional de cada pantalla:
`docs/analisis.md` → "Descripción de las pantallas".

## Cómo maquetar una pantalla

1. Cargar la skill `figma-design-to-code`, crear sesión de Figma y pedir primero `get_metadata` del nodo
   de esa pantalla (tabla de abajo): devuelve un árbol corto con los ids. Después `get_design_context`
   **solo del frame `Contenido`**: el menú lateral ya está hecho (`base-01`) y se repite en todas las
   pantallas, casi la mitad del volumen. Los diálogos ya son pequeños: su nodo directamente. No pedir
   la página entera: ocupa >150.000 caracteres.
2. Colores y tipografía **solo** desde `static/css/tokens.css`. Si falta un token: `get_variable_defs`
   sobre el nodo y añadirlo allí, nunca un color suelto en una plantilla.
3. Reutilizar las macros de `templates/components/` (botón, etiqueta de estado, campo, menú lateral).
4. Verificar con un E2E y una captura comparada con `get_screenshot` del mismo nodo.

## Pantallas (página "Pantallas · Iteración 1", 1366 px de ancho)

| # | Pantalla | Nodo | Ruta | Casos de uso | MVP |
|---|---|---|---|---|---|
| 01 | Inicio | `2:4` | `/` | CU-005, CU-006, CU-007 (resultados); inicio de CU-001, CU-004, CU-009 | Sí |
| 02 | Inventario | `2:181` | `/inventario` | CU-002; inicio de CU-010 | Sí |
| 03 | Ficha de producto | `2:495` | `/productos/{id}` | CU-002, CU-003, CU-004 | Sí (sin editar/eliminar) |
| 04 | Registrar entrada | `3:309` | `/entradas/nueva` | CU-001 | Sí (sin QR; varios envíos, ADR-007) |
| 05 | Caducidades | `3:508` | `/caducidades` | CU-005, CU-006; inicio de CU-004 | Sí |
| 06 | Compra sugerida | `3:688` | `/compra-sugerida` | CU-009, CU-014 | Sí (catálogo de prueba, REGN-018) |
| 07 | Pedidos | `4:584` | `/pedidos` | CU-013 | Sí |
| 08 | Proveedores | `4:806` | `/proveedores` | CU-012, CU-018 | Sí (sin pedido mínimo: ADR-006) |
| 09 | Catálogo | `5:756` | `/catalogo` | CU-008, CU-011, CU-015 | Sí |
| 10 | Perfil | `5:1015` | `/perfil` | apoyo a CU-005/CU-007 | Sí |
| 11 | Grupo funcional | `15:1147` | `/grupos/{id}` | CU-008, CU-011, CU-015 | Sí |

## Diálogos (página "Componentes", sección `105:1295`; vistas superpuestas en la página de pantallas)

| Diálogo | Nodo | Se abre desde | CU | MVP |
|---|---|---|---|---|
| Nuevo producto | `105:1160` | 02, 11 | CU-010 | Sí |
| Editar producto | `105:1105` | 03 | CU-016 | No |
| Eliminar producto | `105:1117` | 03 | CU-017 | No |
| Abrir envase | `105:1063` | 03 | CU-003 | Sí |
| Retirar envase | `105:1040` | 01, 03, 05 | CU-004 | Sí |
| Escanear QR | `105:975` | 04 | CU-001 | No (botón deshabilitado) |
| Entrada sin pedido | `105:1014` | 04 | CU-001 | Sí |
| Nuevo proveedor | `105:1249` | 08 | CU-012 | Sí |
| Editar proveedor | `105:1284` | 08 | CU-018 | Sí |
| Nuevo grupo | `105:1199` | 09 | CU-015 | Sí |
| Nueva marca | `105:1214` | 09 | CU-019 | Sí |
| Eliminar grupo | `105:1172` | 11 | CU-015 | Sí |

## Componentes (página "Componentes", `1:29`)

| Componente | Nodo | Variantes |
|---|---|---|
| Botón | `1:36` | Primario (azul relleno), Secundario (blanco con borde), Peligro |
| Etiqueta de estado | `1:71` | Caducado, Urgente, Próximo, Stock bajo, Correcto, Pendiente |
| Campo | `1:78` | Texto, Selector |
| Menú lateral | `1:682` | Activo = cada una de las 9 entradas del menú |

## Convenciones visibles (del análisis, "Elementos comunes")

- Etiquetas: rojo = caducado o ≤ 3 días; ámbar = 15 días, 27 días o stock bajo; verde = correcto / en stock;
  gris = sin existencias / fuera de stock.
- Acciones de fila como enlaces: azul las normales, rojo las que retiran o eliminan.
- Existencias en unidades y, entre paréntesis, en envases (REGN-010). Importes en euros con 2 decimales.
  Fechas `dd/mm/aaaa`.

## Tokens (variables de Figma → `static/css/tokens.css`)

`acento/base #0066c0` · `acento/fuerte #00529b` · `acento/suave #e6f3fa` · `texto/primario #172b3a` ·
`texto/secundario #566a78` · `borde/base #dae4ea` · `fondo/superficie #ffffff` · `fondo/pagina #f4f8fa` ·
`estado/rojo-{punto #d9443a, texto #a12b22, fondo #fdedeb}` · `estado/ambar-{punto #e39b19, texto #855400, fondo #fef4e0}`.
Tipografía Inter: Título 22/28 medio · Sección 17/24 medio · Cuerpo 14/20 · Cuerpo destacado 14/20 medio ·
Auxiliar 13/18 · Etiqueta 13/18 medio · Métrica 26/32 medio. Los tokens verde y gris se leerán de la
pantalla que los use.
