"""ent-02 (CU-001, REGN-015, REGN-016, ADR-007): recepción de un pedido en uno o varios envíos.
Hoy = 25/11/2026."""

import re
from datetime import date
from typing import Any

from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import select

from app.db.models import (
    Envase,
    GrupoFuncional,
    LineaPedido,
    Lote,
    Marca,
    Pedido,
    Producto,
    Proveedor,
)
from app.domain.pedidos import EstadoPedido, estado_pedido
from app.domain.stock import EstadoEnvase

LOTE_A = ("A", "01/01/2028", "3")


def _texto(html: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def _sesion(cliente: TestClient):  # type: ignore[no-untyped-def]
    return cliente.app.state.sesiones()  # type: ignore[attr-defined]


def _escenario(cliente: TestClient) -> dict[str, int]:
    """Un pedido (P1, Fresco): gasa 5 envases a 7,20 € y guante 3 a 9,50 €."""
    with _sesion(cliente) as s:
        prov = Proveedor(nombre="Fresco Podología", clave="fresco")
        grupo = GrupoFuncional(nombre="Curas", clave="curas")
        marca = Marca(nombre="M", clave="m")
        s.add_all([prov, grupo, marca])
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
        pedido = Pedido(
            proveedor_id=prov.id,
            fecha_realizacion=date(2026, 11, 10),
            gastos_centimos=0,
            lineas=[
                LineaPedido(producto_id=gasa.id, envases=5, precio_centimos=720),
                LineaPedido(producto_id=guante.id, envases=3, precio_centimos=950),
            ],
        )
        s.add(pedido)
        s.commit()
        l1, l2 = pedido.lineas
        return {"pedido": pedido.id, "l1": l1.id, "l2": l2.id, "gasa": gasa.id, "guante": guante.id}


def _enviar(
    cliente: TestClient,
    ids: dict[str, int],
    accion: str = "confirmar",
    *,
    l1: list[tuple[str, str, str]] | None = None,
    l2: list[tuple[str, str, str]] | None = None,
    recepcion: str = "25/11/2026",
    confirmado: str = "",
) -> Response:
    """POST de la recepción; cada línea lleva filas (lote, caducidad, envases)."""
    datos: dict[str, Any] = {"pedido": ids["pedido"], "accion": accion, "recepcion": recepcion}
    if confirmado:
        datos["confirmado"] = confirmado
    for clave, filas in (("l1", l1 or []), ("l2", l2 or [])):
        datos[f"lote_{ids[clave]}"] = [f[0] for f in filas]
        datos[f"caducidad_{ids[clave]}"] = [f[1] for f in filas]
        datos[f"envases_{ids[clave]}"] = [f[2] for f in filas]
    return cliente.post("/entradas/pedido", data=datos, follow_redirects=False)


def _estado(cliente: TestClient, pedido_id: int) -> tuple[EstadoPedido, date | None]:
    with _sesion(cliente) as s:
        p = s.get(Pedido, pedido_id)
        assert p is not None
        recibidos = sum(x.envases_recibidos for x in p.lineas)
        pedidos = sum(x.envases for x in p.lineas)
        return estado_pedido(p.fecha_entrega, recibidos, pedidos), p.fecha_entrega


def _nada_registrado(cliente: TestClient) -> bool:
    with _sesion(cliente) as s:
        return s.scalars(select(Lote)).first() is None


def test_ent_02_paso1_se_muestran_los_pedidos_pendientes_y_sus_lineas(cliente: TestClient) -> None:
    """ent-02-01: el selector lista los pendientes; al elegir uno, sus líneas con envases pedidos,
    recibidos, pendientes y precio por envase."""
    ids = _escenario(cliente)
    inicial = _texto(cliente.get("/entradas/nueva").text)
    assert "P-0001 · Fresco Podología · 10/11/2026" in inicial
    assert "No hay pedidos pendientes" not in inicial
    assert "Pedidos 5 envases" not in inicial
    t = _texto(cliente.get(f"/entradas/nueva?pedido={ids['pedido']}").text)
    assert "Gasa estéril Pedidos 5 envases · ya recibidos 0 · pendientes 5 · 7,20 € por envase" in t
    assert "Guante nitrilo Pedidos 3 envases · ya recibidos 0 · pendientes 3 · 9,50 € por" in t
    assert "Sin recibir" in t


def test_ent_02_paso1_pedido_inexistente_o_ya_entregado_es_404(cliente: TestClient) -> None:
    """ent-02-01: solo se reciben pedidos pendientes (REGN-015)."""
    ids = _escenario(cliente)
    assert cliente.get("/entradas/nueva?pedido=999").status_code == 404
    with _sesion(cliente) as s:
        p = s.get(Pedido, ids["pedido"])
        assert p is not None
        p.fecha_entrega = date(2026, 11, 20)
        s.commit()
    assert cliente.get(f"/entradas/nueva?pedido={ids['pedido']}").status_code == 404


def test_ent_02_paso2_la_fecha_de_recepcion_propuesta_es_hoy(cliente: TestClient) -> None:
    """ent-02-02: el campo de fecha de recepción trae la fecha del Reloj."""
    ids = _escenario(cliente)
    html = cliente.get(f"/entradas/nueva?pedido={ids['pedido']}").text
    assert re.search(r'name="recepcion"[^>]*value="25/11/2026"', html)


def test_ent_02_paso3_anadir_y_quitar_lotes_de_una_linea(cliente: TestClient) -> None:
    """ent-02-03: «Añadir otro lote a esta línea» suma una fila y «Quitar» la elimina, sin perder
    lo escrito en las demás, y no registra nada."""
    ids = _escenario(cliente)
    html = _enviar(cliente, ids, f"anadir:{ids['l1']}", l1=[("A", "01/01/2028", "2")]).text
    assert html.count(f'name="lote_{ids["l1"]}"') == 2
    assert 'value="A"' in html
    dos = [("A", "01/01/2028", "2"), ("B", "02/02/2028", "1")]
    html = _enviar(cliente, ids, f"quitar:{ids['l1']}:0", l1=dos).text
    assert html.count(f'name="lote_{ids["l1"]}"') == 1
    assert 'value="B"' in html and 'value="A"' not in html
    assert _nada_registrado(cliente)


def test_ent_02_paso3_datos_incorrectos_no_registran_nada(cliente: TestClient) -> None:
    """ent-02-03: lote sin número, fecha mal escrita, caducado o de más → 422 y nada se guarda."""
    ids = _escenario(cliente)
    r = _enviar(cliente, ids, l1=[("", "31/02/2027", "x")])
    assert r.status_code == 422
    t = _texto(r.text)
    assert "Indica el número de lote" in t and "Indica la fecha de caducidad" in t
    assert "Indica un número entero de envases" in t
    r = _enviar(cliente, ids, l1=[("A", "24/11/2026", "1")])
    assert r.status_code == 422 and "El lote está caducado" in _texto(r.text)
    r = _enviar(cliente, ids, l1=[("A", "01/01/2028", "6")])
    assert r.status_code == 422
    assert "No puedes recibir más envases de los que faltan" in _texto(r.text)
    r = _enviar(cliente, ids)
    assert r.status_code == 422 and "Indica al menos un lote" in _texto(r.text)
    r = _enviar(cliente, ids, l1=[("A", "01/01/2028", "1")], recepcion="ayer")
    assert r.status_code == 422 and "Indica la fecha de recepción" in _texto(r.text)
    assert _nada_registrado(cliente)
    assert _estado(cliente, ids["pedido"])[0] is EstadoPedido.PENDIENTE


def test_ent_02_paso4_envio_incompleto_avisa_y_pide_confirmacion(cliente: TestClient) -> None:
    """ent-02-04: 3 envases en una línea de 5 → diferencia, aviso y confirmación; al confirmar, el
    pedido sigue pendiente («Recibido parcialmente») sin fecha de entrega."""
    ids = _escenario(cliente)
    guante = [("G", "01/01/2028", "3")]
    r = _enviar(cliente, ids, l1=[LOTE_A], l2=guante)
    assert r.status_code == 200  # aún no se ha registrado
    t = _texto(r.text)
    assert "Se darán de alta 6 envases en 2 lotes" in t
    assert "Gasa estéril: recibes 3 y faltan 2 envases. La línea quedará pendiente por 2" in t
    assert 'name="confirmado"' in r.text
    assert _nada_registrado(cliente)
    r = _enviar(cliente, ids, l1=[LOTE_A], l2=guante, confirmado="1")
    assert r.status_code == 303
    assert r.headers["location"] == f"/entradas/nueva?recibido={ids['pedido']}"
    assert _estado(cliente, ids["pedido"]) == (EstadoPedido.PARCIAL, None)
    aviso = _texto(cliente.get(r.headers["location"]).text)
    assert "Entrada registrada. El pedido P-0001 sigue pendiente de recibir lo que falta" in aviso
    t = _texto(cliente.get(f"/entradas/nueva?pedido={ids['pedido']}").text)
    assert "3 de 5 envases" in t and "ya recibidos 3 · pendientes 2" in t
    assert "Esta línea ya está completa" in t  # el guante, con sus 3 envases


def test_ent_02_paso5_segundo_envio_completa_el_pedido(cliente: TestClient) -> None:
    """ent-02-05: el segundo envío con los 2 que faltan registra sus lotes con su fecha de
    recepción y el pedido queda Entregado, con fecha de entrega."""
    ids = _escenario(cliente)
    _enviar(cliente, ids, l1=[LOTE_A], l2=[("G", "01/01/2028", "3")], confirmado="1")
    r = _enviar(cliente, ids, l1=[("B", "02/02/2028", "2")], recepcion="27/11/2026")
    assert r.status_code == 303  # completo: no pide confirmación
    assert _estado(cliente, ids["pedido"]) == (EstadoPedido.ENTREGADO, date(2026, 11, 27))
    with _sesion(cliente) as s:
        b = s.scalars(select(Lote).where(Lote.numero == "B")).one()
        assert b.fecha_recepcion == date(2026, 11, 27) and len(b.envases) == 2
    assert "ha quedado completo" in _texto(cliente.get(r.headers["location"]).text)
    assert cliente.get(f"/entradas/nueva?pedido={ids['pedido']}").status_code == 404


def test_ent_02_paso6_cerrar_como_incompleto(cliente: TestClient) -> None:
    """ent-02-06: «Cerrar como incompleto» con envases pendientes → fecha de entrega y estado
    Cerrado incompleto; ya no se espera lo que falta."""
    ids = _escenario(cliente)
    html = cliente.get(f"/entradas/nueva?pedido={ids['pedido']}").text
    assert "Cerrar como incompleto" in html
    _enviar(cliente, ids, l1=[LOTE_A], confirmado="1")
    r = _enviar(cliente, ids, "cerrar", recepcion="28/11/2026")
    assert r.status_code == 303
    assert _estado(cliente, ids["pedido"]) == (EstadoPedido.CERRADO, date(2026, 11, 28))
    assert "se ha cerrado como incompleto" in _texto(cliente.get(r.headers["location"]).text)
    assert "No hay pedidos pendientes" in _texto(cliente.get("/entradas/nueva").text)


def test_ent_02_paso6_cerrar_registra_tambien_los_lotes_escritos(cliente: TestClient) -> None:
    """ent-02-06: lo escrito en el formulario al cerrar también se da de alta."""
    ids = _escenario(cliente)
    _enviar(cliente, ids, "cerrar", l1=[("A", "01/01/2028", "2")])
    with _sesion(cliente) as s:
        assert len(s.scalars(select(Lote)).all()) == 1
    assert _estado(cliente, ids["pedido"])[0] is EstadoPedido.CERRADO


def test_ent_02_paso7_cada_lote_guarda_recepcion_y_linea_y_actualiza_existencias(
    cliente: TestClient,
) -> None:
    """ent-02-07 (REGN-016): el lote lleva su fecha de recepción, la línea y el producto de la
    línea; los envases quedan en stock y las existencias suben tras cada envío."""
    ids = _escenario(cliente)
    gasa = [("A", "01/01/2028", "2"), ("B", "02/02/2028", "1")]
    _enviar(cliente, ids, l1=gasa, l2=[("G", "01/01/2028", "3")], confirmado="1")
    with _sesion(cliente) as s:
        lotes = {x.numero: x for x in s.scalars(select(Lote))}
        assert lotes["A"].linea_id == ids["l1"] and lotes["A"].producto_id == ids["gasa"]
        assert lotes["G"].linea_id == ids["l2"] and lotes["G"].producto_id == ids["guante"]
        assert lotes["A"].fecha_recepcion == date(2026, 11, 25)
        assert lotes["A"].proveedor_id is not None
        envases = s.scalars(select(Envase)).all()
        assert len(envases) == 6 and all(e.estado is EstadoEnvase.EN_STOCK for e in envases)
    assert "30 u. (3 envases)" in _texto(cliente.get(f"/productos/{ids['gasa']}").text)
    _enviar(cliente, ids, l1=[("C", "03/03/2028", "2")])
    assert "50 u. (5 envases)" in _texto(cliente.get(f"/productos/{ids['gasa']}").text)


def test_ent_02_paso8_cancelar_no_registra_nada(cliente: TestClient) -> None:
    """ent-02-08: «Cancelar» es un enlace GET a la pantalla sin pedido; ninguna petición GET
    escribe y el pedido sigue pendiente."""
    ids = _escenario(cliente)
    html = cliente.get(f"/entradas/nueva?pedido={ids['pedido']}").text
    assert 'href="/entradas/nueva">Cancelar' in html
    assert cliente.get("/entradas/nueva").status_code == 200
    assert _nada_registrado(cliente)
    assert _estado(cliente, ids["pedido"]) == (EstadoPedido.PENDIENTE, None)


def test_ent_02_paso9_la_ficha_del_producto_muestra_sus_pedidos(cliente: TestClient) -> None:
    """ent-02-09: tras recibir el pedido, «Pedidos en los que aparece» lista pedido, proveedor,
    cantidad, precio por envase y fecha de entrega; el lote indica el pedido por el que llegó."""
    ids = _escenario(cliente)
    antes = _texto(cliente.get(f"/productos/{ids['gasa']}").text)
    assert "P-0001 Fresco Podología 5 envases 7,20 € Pendiente de recibir" in antes
    _enviar(
        cliente,
        ids,
        l1=[("A", "01/01/2028", "5")],
        l2=[("G", "01/01/2028", "3")],
        recepcion="26/11/2026",
    )
    t = _texto(cliente.get(f"/productos/{ids['gasa']}").text)
    assert "Pedidos en los que aparece" in t
    assert "P-0001 Fresco Podología 5 envases 7,20 € 26/11/2026" in t
    assert "pedido P-0001" in t
    otra = _texto(cliente.get(f"/productos/{ids['guante']}").text)
    assert "P-0001 Fresco Podología 3 envases 9,50 € 26/11/2026" in otra


def test_ent_02_paso9_producto_sin_pedidos(cliente: TestClient) -> None:
    """ent-02-09: sin pedidos, la sección lo dice."""
    _escenario(cliente)
    with _sesion(cliente) as s:
        marca = s.scalars(select(Marca)).one()
        grupo = s.scalars(select(GrupoFuncional)).one()
        p = Producto(
            nombre="Otro", clave="otro", marca_id=marca.id, grupo_id=grupo.id, unidades_por_envase=1
        )
        s.add(p)
        s.commit()
        otro = p.id
    assert "no aparece en ningún pedido" in _texto(cliente.get(f"/productos/{otro}").text)
