"""inicio-01 (CU-005, CU-006, CU-007, REGN-001, REGN-014): reglas puras del panel de Inicio.
Hoy = 25/11/2026."""

from datetime import date
from decimal import Decimal

from app.domain.alertas import EnvaseRevisable, GrupoRevisable
from app.domain.inicio import (
    Accion,
    EnvaseInicio,
    PedidoPendiente,
    panel,
    texto_plazos,
    texto_ultimo_envio,
)
from app.web.formatos import euros

HOY = date(2026, 11, 25)


def _envase(
    n: int, producto: str, lote: str, caducidad: date, apertura: date | None = None
) -> EnvaseInicio:
    validez = 6 if apertura else None
    return EnvaseInicio(EnvaseRevisable(n, producto, lote, caducidad, apertura, validez), n, n)


def test_inicio_01_paso1_indicadores_y_etiquetas() -> None:
    """Caducado, 3 días, 13 días y 29 días; un envase lejano no genera alerta (cuenta aparte)."""
    p = panel(
        [
            _envase(1, "Povidona", "L223", date(2026, 11, 5)),
            _envase(2, "Gasa", "G88", date(2026, 11, 28)),
            _envase(3, "Vaselina", "V12", date(2026, 12, 8)),
            _envase(4, "Pomada", "P1", date(2026, 12, 24)),
            _envase(5, "Lejano", "X", date(2030, 1, 1)),
        ],
        [],
        HOY,
    )
    assert (p.caducados, p.proximos, p.grupos_stock_bajo) == (1, 3, 0)
    assert [(a.etiqueta, a.tono) for a in p.alertas] == [
        ("Caducado", "rojo"),
        ("3 días", "rojo"),
        ("13 días", "ambar"),
        ("29 días", "ambar"),
    ]


def test_inicio_01_paso1_hoy_aun_es_valido_y_31_dias_no_cuenta() -> None:
    p = panel(
        [
            _envase(1, "Hoy", "A", HOY),
            _envase(2, "Treinta", "B", date(2026, 12, 25)),
            _envase(3, "Treinta y uno", "C", date(2026, 12, 26)),
        ],
        [],
        HOY,
    )
    assert (p.caducados, p.proximos) == (0, 2)
    assert p.alertas[0].etiqueta == "0 días"


def test_inicio_01_paso2_detalle_de_envase_y_de_grupo() -> None:
    """Lote y fecha límite; si la apertura adelanta el límite, se indica la apertura (REGN-001)."""
    grupos = [GrupoRevisable(7, "Hojas de bisturí nº 15", 50, 100)]
    p = panel(
        [
            _envase(1, "Povidona yodada 125 ml", "L223", date(2026, 11, 5)),
            _envase(2, "Clorhexidina 2 % 250 ml", "L301", date(2027, 6, 1), date(2026, 5, 14)),
        ],
        grupos,
        HOY,
    )
    assert p.alertas[1].detalle == "Lote L301 · abierto el 14/05/2026 · fecha límite 14/11/2026"
    assert p.alertas[0].detalle == "Lote L223 · fecha límite de uso 05/11/2026"
    assert p.alertas[2].titulo == "Grupo Hojas de bisturí nº 15"
    assert p.alertas[2].detalle == "50 de 100 unidades mínimas"
    assert p.alertas[2].etiqueta == "Stock bajo"


def test_inicio_01_paso2_stock_bajo_solo_bajo_el_minimo() -> None:
    """REGN-014: igual al mínimo, sin mínimo o con mínimo 0 no es stock bajo."""
    p = panel(
        [],
        [
            GrupoRevisable(1, "Igual", 100, 100),
            GrupoRevisable(2, "Sin mínimo", 0, None),
            GrupoRevisable(3, "Mínimo cero", 0, 0),
            GrupoRevisable(4, "Bajo", 99, 100),
        ],
        HOY,
    )
    assert p.grupos_stock_bajo == 1
    assert [a.grupo_id for a in p.alertas] == [4]


def test_inicio_01_paso3_acciones_por_tipo_de_alerta() -> None:
    p = panel(
        [_envase(1, "A", "L", date(2026, 11, 1)), _envase(2, "B", "L", date(2026, 12, 1))],
        [GrupoRevisable(9, "G", 1, 5)],
        HOY,
    )
    assert [a.accion for a in p.alertas] == [Accion.RETIRAR, Accion.SUGERIR, Accion.SUGERIR]


def test_inicio_01_paso4_pedido_pendiente_se_describe_con_importe() -> None:
    pedido = PedidoPendiente(
        1, "P-0042", "Fresco Podología", date(2026, 11, 10), 3, Decimal("100.3")
    )
    assert euros(pedido.importe) == "100,30 €"


def test_inicio_01_paso5_plazos_y_ultimo_envio() -> None:
    assert texto_plazos() == "30, 15, 3 y 0 días"
    assert texto_ultimo_envio(HOY, HOY, 8) == "Último envío: hoy a las 08:00"
    assert texto_ultimo_envio(date(2026, 11, 24), HOY, 8) == "Último envío: ayer a las 08:00"
    assert (
        texto_ultimo_envio(date(2026, 11, 20), HOY, 8) == "Último envío: el 20/11/2026 a las 08:00"
    )
    assert texto_ultimo_envio(None, HOY, 8) == "Aún no se ha enviado ningún aviso"
