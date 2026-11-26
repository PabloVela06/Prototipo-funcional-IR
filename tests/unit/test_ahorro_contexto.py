"""Medidas de ahorro de contexto del harness: archivar el Historial de PROGRESS.md y dividir
docs/requisitos.md en un archivo por código."""

import importlib.util
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]


def _cargar(nombre: str):  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / "scripts" / f"{nombre}.py")
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


archivar_historial = _cargar("archivar_historial")
dividir_requisitos = _cargar("dividir_requisitos")

PROGRESS = """# Progreso

## Estado actual
- **En curso:** nada.

## Historial
### 2026-11-27 · tres
- Hecho: C.

### 2026-11-26 · dos
- Hecho: B.

### 2026-11-25 · uno
- Hecho: A.
"""


def test_archivar_deja_solo_la_ultima_entrada_y_mueve_el_resto() -> None:
    """PROGRESS.md conserva la entrada más reciente; las demás van a historial.md, más reciente
    primero, sin perder ninguna."""
    nuevo, historial, n = archivar_historial.archivar(PROGRESS, "")
    assert n == 2
    assert "### 2026-11-27 · tres" in nuevo
    assert "dos" not in nuevo and "uno" not in nuevo
    assert historial.index("### 2026-11-26 · dos") < historial.index("### 2026-11-25 · uno")
    assert historial.startswith("# Historial de sesiones (archivo)")


def test_archivar_antepone_lo_nuevo_a_lo_ya_archivado() -> None:
    """Las entradas que se archivan ahora son más recientes que las que ya había: van arriba."""
    _, historial, _ = archivar_historial.archivar(PROGRESS, "")
    otro = PROGRESS.replace(
        "### 2026-11-27 · tres", "### 2026-11-28 · cuatro\n- Hecho: D.\n\n### 2026-11-27 · tres"
    )
    _, nuevo_historial, n = archivar_historial.archivar(otro, historial)
    assert n == 3
    orden = [nuevo_historial.index(f"· {x}") for x in ["tres", "dos", "uno"]]
    assert orden == sorted(orden)


def test_archivar_no_toca_nada_si_ya_hay_una_sola_entrada() -> None:
    """Con una entrada no hay nada que mover: es idempotente."""
    nuevo, historial, _ = archivar_historial.archivar(PROGRESS, "")
    otra_vez, historial2, n = archivar_historial.archivar(nuevo, historial)
    assert (n, otra_vez, historial2) == (0, nuevo, historial)


def test_archivar_respeta_las_secciones_posteriores_al_historial() -> None:
    """Si hubiera otra sección `## ` después del Historial, no se archiva con él."""
    con_cola = PROGRESS + "\n## Apéndice\ntexto final\n"
    nuevo, historial, n = archivar_historial.archivar(con_cola, "")
    assert n == 2 and "## Apéndice\ntexto final" in nuevo and "Apéndice" not in historial


def test_progress_real_conserva_una_sola_entrada_de_historial() -> None:
    """Lo que exige check_progress.py: tras cada cierre, el Historial de PROGRESS.md tiene una
    única entrada (ejecuta `uv run python scripts/archivar_historial.py` si falla)."""
    texto = (RAIZ / "PROGRESS.md").read_text(encoding="utf-8")
    historial = texto.split("\n## Historial", 1)[1]
    assert historial.count("\n### ") == 1


FUENTE = """# Requisitos

## Casos de uso

### CU-011 · Establecer el stock mínimo

**Secuencia normal:**

1. Paso uno.

### CU-016 · Modificar un producto *(fuera del MVP)*

## Reglas de negocio

- **REGN-014 · Stock mínimo por grupo**: Cada grupo tiene un mínimo.
  Continúa en otra línea.
- **RQF-001 · Alta de productos**: El sistema permitirá el alta.
"""


def test_dividir_genera_un_archivo_por_caso_de_uso_y_por_regla() -> None:
    """Un archivo por código, con su caso de uso completo o su regla (varias líneas unidas), y un
    índice con código, título y enlace; el sufijo «(fuera del MVP)» no entra en el título."""
    archivos = dividir_requisitos.dividir(FUENTE)
    assert set(archivos) == {"CU-011.md", "CU-016.md", "REGN-014.md", "RQF-001.md", "INDICE.md"}
    assert "1. Paso uno." in archivos["CU-011.md"]
    assert archivos["REGN-014.md"].endswith("Cada grupo tiene un mínimo. Continúa en otra línea.\n")
    assert "| CU-016 | Modificar un producto | [CU-016.md](CU-016.md) |" in archivos["INDICE.md"]


def test_dividir_no_mezcla_un_caso_de_uso_con_el_siguiente() -> None:
    """El archivo de un caso de uso termina donde empieza el siguiente encabezado."""
    assert "CU-016" not in dividir_requisitos.dividir(FUENTE)["CU-011.md"]
    assert "REGN-014" not in dividir_requisitos.dividir(FUENTE)["CU-016.md"]


def test_docs_req_esta_al_dia_con_requisitos_md() -> None:
    """docs/req/ es un derivado: si docs/requisitos.md cambia (p. ej. tras exportar de PROTEUS) hay
    que regenerarlo con `uv run python scripts/dividir_requisitos.py`."""
    assert dividir_requisitos.problemas() == []


def test_el_archivo_de_un_caso_de_uso_es_mucho_mas_pequeno_que_requisitos_md() -> None:
    """El motivo de la medida: leer CU-011 cuesta una fracción de leer todos los requisitos."""
    entero = (RAIZ / "docs" / "requisitos.md").stat().st_size
    assert (RAIZ / "docs" / "req" / "CU-011.md").stat().st_size < entero / 10
