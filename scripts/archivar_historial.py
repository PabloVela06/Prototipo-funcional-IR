"""Archiva el Historial de PROGRESS.md: deja solo la entrada más reciente y mueve las demás a
docs/historial.md.

Uso: uv run python scripts/archivar_historial.py

Motivo (ahorro de contexto): PROGRESS.md lo lee entero cada sesión y cada subagente, y el
Historial crece con cada funcionalidad sin que nadie relea lo antiguo. Lo antiguo sigue en el
repo (`docs/historial.md`, que no se carga al iniciar). `check_progress.py` exige que PROGRESS.md
conserve una sola entrada: cerrar una funcionalidad sin archivar falla en `make check`.
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PROGRESS = RAIZ / "PROGRESS.md"
HISTORIAL = RAIZ / "docs" / "historial.md"
CABECERA = (
    "# Historial de sesiones (archivo)\n\n"
    "Entradas antiguas de la sección «Historial» de `PROGRESS.md`, la más reciente primero.\n"
    "Las mueve `scripts/archivar_historial.py` al cerrar cada funcionalidad: `PROGRESS.md`\n"
    "conserva solo la última. No se carga al iniciar la sesión: consúltalo con Grep cuando\n"
    "necesites saber por qué se hizo algo.\n"
)


def archivar(progress: str, historial: str) -> tuple[str, str, int]:
    """Devuelve (PROGRESS.md nuevo, historial.md nuevo, nº de entradas archivadas).

    Las entradas empiezan por una línea `### `; se conserva la primera (la más reciente).
    """
    lineas = progress.split("\n")
    if "## Historial" not in lineas:
        return progress, historial, 0
    inicio = lineas.index("## Historial")
    siguientes = (n for n in range(inicio + 1, len(lineas)) if lineas[n].startswith("## "))
    fin = next(siguientes, len(lineas))
    entradas = [n for n in range(inicio + 1, fin) if lineas[n].startswith("### ")]
    if len(entradas) <= 1:
        return progress, historial, 0

    archivadas = "\n".join(lineas[entradas[1] : fin]).rstrip("\n") + "\n"
    nuevo_progress = "\n".join(lineas[: entradas[1]]).rstrip("\n") + "\n"
    if fin < len(lineas):
        nuevo_progress += "\n" + "\n".join(lineas[fin:])

    if not historial.strip():
        nuevo_historial = CABECERA + "\n" + archivadas
    else:
        posicion = historial.find("\n### ")
        if posicion == -1:
            nuevo_historial = historial.rstrip("\n") + "\n\n" + archivadas
        else:
            cabecera, resto = historial[: posicion + 1], historial[posicion + 1 :]
            nuevo_historial = cabecera + archivadas.rstrip("\n") + "\n\n" + resto
    return nuevo_progress, nuevo_historial, len(entradas) - 1


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    crudo = PROGRESS.read_bytes().decode("utf-8")
    usa_crlf = "\r\n" in crudo
    progress = crudo.replace("\r\n", "\n")
    historial = HISTORIAL.read_text(encoding="utf-8") if HISTORIAL.exists() else ""
    nuevo_progress, nuevo_historial, n = archivar(progress, historial)
    if n == 0:
        print("Historial de PROGRESS.md: nada que archivar.")
        return 0
    if usa_crlf:
        nuevo_progress = nuevo_progress.replace("\n", "\r\n")
    PROGRESS.write_bytes(nuevo_progress.encode("utf-8"))
    HISTORIAL.parent.mkdir(parents=True, exist_ok=True)
    HISTORIAL.write_bytes(nuevo_historial.encode("utf-8"))
    print(f"Archivadas {n} entradas en docs/historial.md; PROGRESS.md conserva la última.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
