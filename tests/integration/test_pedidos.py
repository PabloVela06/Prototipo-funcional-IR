"""ped-01 (CU-013, REGN-015, REGN-017): pantalla 07 · Pedidos y pedidos en la ficha del proveedor.
Hoy = 25/11/2026."""

import re
from datetime import date

from fastapi.testclient import TestClient

from app.db.models import GrupoFuncional, LineaPedido, Marca, Pedido, Producto, Proveedor


def _texto(html: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def _sesion(cliente: TestClient):  # type: ignore[no-untyped-def]
    return cliente.app.state.sesiones()  # type: ignore[attr-defined]


def _escenario(cliente: TestClient) -> dict[str, int]:
    """Dos proveedores y dos compras: 10/11 (P1 Fresco, P2 Farmacia) y 03/03 (P3 Fresco)."""
    with _sesion(cliente) as s:
        fresco = Proveedor(nombre="Fresco Podología", clave="fresco")
        farm = Proveedor(nombre="Farmacia local", clave="farmacia")
        grupo = GrupoFuncional(nombre="Curas", clave="curas")
        marca = Marca(nombre="M", clave="m")
        s.add_all([fresco, farm, grupo, marca])
        s.flush()
        gasa = Producto(
            nombre="Gasa estéril",
            clave="gasa",
            marca_id=marca.id,
            grupo_id=grupo.id,
            unidades_por_envase=10,
        )
        guante = Producto(
            nombre="Guante nitrilo",
            clave="guante",
            marca_id=marca.id,
            grupo_id=grupo.id,
            unidades_por_envase=10,
        )
        s.add_all([gasa, guante])
        s.flush()
        nov = date(2026, 11, 10)
        p1 = Pedido(
            proveedor_id=fresco.id,
            fecha_realizacion=nov,
            gastos_centimos=0,
            lineas=[
                LineaPedido(
                    producto_id=gasa.id, envases=5, precio_centimos=720, envases_recibidos=3
                )
            ],
        )
        p2 = Pedido(
            proveedor_id=farm.id,
            fecha_realizacion=nov,
            gastos_centimos=600,
            lineas=[LineaPedido(producto_id=guante.id, envases=3, precio_centimos=950)],
        )
        p3 = Pedido(
            proveedor_id=fresco.id,
            fecha_realizacion=date(2026, 3, 3),
            fecha_entrega=date(2026, 3, 5),
            gastos_centimos=0,
            lineas=[
                LineaPedido(
                    producto_id=gasa.id, envases=2, precio_centimos=600, envases_recibidos=2
                )
            ],
        )
        s.add_all([p1, p2, p3])
        s.commit()
        return {"p1": p1.id, "p2": p2.id, "p3": p3.id, "fresco": fresco.id, "farm": farm.id}


def test_ped_01_paso1_sin_pedidos_informa_de_que_no_hay_ninguno(cliente: TestClient) -> None:
    html = cliente.get("/pedidos").text
    assert "No hay ningún pedido registrado" in _texto(html)
    assert "<table" not in html


def test_ped_01_paso2_se_agrupan_por_compra_de_la_mas_reciente_a_la_mas_antigua(
    cliente: TestClient,
) -> None:
    _escenario(cliente)
    texto = _texto(cliente.get("/pedidos").text)
    assert texto.index("Compra del 10/11/2026") < texto.index("Compra del 03/03/2026")
    nueva = texto.index("Compra del 10/11/2026")
    assert nueva < texto.index("P-0001") < texto.index("P-0002") < texto.index("Compra del 03/03")
    assert texto.index("Compra del 03/03/2026") < texto.index("P-0003")


def test_ped_01_paso3_cada_pedido_muestra_importes_y_estado(cliente: TestClient) -> None:
    ids = _escenario(cliente)
    html = cliente.get("/pedidos").text
    filas = {
        m.group(1): _texto(m.group(0))
        for m in re.finditer(r'<tr class="fila-pedido" data-pedido="([^"]+)">.*?</tr>', html, re.S)
    }
    assert ids["p1"] == 1
    assert "Fresco Podología 36,00 € 0,00 € 36,00 € Recibido parcialmente" in filas["P-0001"]
    assert "Farmacia local 28,50 € 6,00 € 34,50 € Pendiente de recibir" in filas["P-0002"]
    assert "12,00 € 0,00 € 12,00 € Entregado 05/03/2026" in filas["P-0003"]


def test_ped_01_paso3_cerrado_incompleto_muestra_su_fecha(cliente: TestClient) -> None:
    ids = _escenario(cliente)
    with _sesion(cliente) as s:
        s.get(LineaPedido, 1).envases_recibidos = 1  # P-0001 recibe 1 de 5
        p = s.get(Pedido, ids["p1"])
        p.fecha_entrega = date(2026, 11, 20)
        s.commit()
    assert "Cerrado incompleto 20/11/2026" in _texto(cliente.get("/pedidos").text)


def test_ped_01_paso4_las_lineas_muestran_producto_envases_precio_subtotal_y_recibidos(
    cliente: TestClient,
) -> None:
    _escenario(cliente)
    html = cliente.get("/pedidos").text
    assert 'aria-expanded="false"' in html
    lineas = [
        _texto(m.group(0))
        for m in re.finditer(r'<tr class="fila-linea-pedido[^>]*>.*?</tr>', html, re.S)
    ]
    assert "Gasa estéril · 5 envases × 7,20 € 36,00 € 3 de 5 recibidos" in lineas[0]
    assert "Guante nitrilo · 3 envases × 9,50 € 28,50 € Sin recibir" in lineas[1]


def test_ped_01_paso5_filtra_por_texto_y_por_estado(cliente: TestClient) -> None:
    _escenario(cliente)
    por_proveedor = _texto(cliente.get("/pedidos?q=farmacia").text)
    assert "P-0002" in por_proveedor and "P-0001" not in por_proveedor
    por_producto = cliente.get("/pedidos?q=GASA").text
    assert "P-0001" in por_producto and "P-0003" in por_producto and "P-0002" not in por_producto
    por_pedido = _texto(cliente.get("/pedidos?q=P-0003").text)
    assert "P-0003" in por_pedido and "P-0001" not in por_pedido
    por_estado = _texto(cliente.get("/pedidos?estado=entregado").text)
    assert "P-0003" in por_estado and "P-0001" not in por_estado
    assert "Compra del 10/11/2026" not in por_estado  # sin pedidos que cumplan, no sale la compra
    assert "Ningún pedido cumple el filtro" in _texto(cliente.get("/pedidos?q=zzz").text)


def test_ped_01_paso6_ficha_del_proveedor_lista_sus_pedidos_y_ultimo_precio(
    cliente: TestClient,
) -> None:
    ids = _escenario(cliente)
    texto = _texto(cliente.get(f"/proveedores?proveedor={ids['fresco']}").text)
    assert "P-0001 10/11/2026 36,00 € Recibido parcialmente" in texto
    assert "P-0003 03/03/2026 12,00 € Entregado 05/03/2026" in texto
    assert "P-0002" not in texto  # es de otro proveedor
    assert "Gasa estéril 7,20 € P-0001" in texto  # el último precio, no el de marzo (6,00 €)
    sin = _texto(cliente.get("/proveedores").text)  # el primero por orden alfabético: Farmacia
    assert "P-0002" in sin


def test_ped_01_paso6_proveedor_sin_pedidos_lo_indica(cliente: TestClient) -> None:
    with _sesion(cliente) as s:
        s.add(Proveedor(nombre="Nuevo", clave="nuevo"))
        s.commit()
    assert "Todavía no hay pedidos a este proveedor" in _texto(cliente.get("/proveedores").text)


def test_ped_01_paso7_solo_el_pedido_pendiente_ofrece_registrar_su_entrada(
    cliente: TestClient,
) -> None:
    ids = _escenario(cliente)
    html = cliente.get("/pedidos").text
    filas = {
        m.group(1): m.group(0)
        for m in re.finditer(r'<tr class="fila-pedido" data-pedido="([^"]+)">.*?</tr>', html, re.S)
    }
    assert f'href="/entradas/nueva?pedido={ids["p2"]}"' in filas["P-0002"]
    assert "Registrar entrada" not in filas["P-0003"]  # entregado


def test_ped_01_el_menu_ya_no_muestra_el_marcador_y_inicio_lista_los_pendientes(
    cliente: TestClient,
) -> None:
    _escenario(cliente)
    assert "marcador" not in cliente.get("/pedidos").text.lower().replace("marcador_", "")
    inicio = _texto(cliente.get("/").text)
    assert "P-0002" in inicio and "P-0003" not in inicio  # REGN-015: sin fecha de entrega
