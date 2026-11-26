"""Divide docs/requisitos.md en un archivo por código en docs/req/ (CU-011.md, REGN-014.md…).

Uso: uv run python scripts/dividir_requisitos.py [--comprobar]

Motivo (ahorro de contexto): docs/requisitos.md pesa ~17.000 tokens y un agente solo necesita el
caso de uso de su funcionalidad y las reglas que cita. Con un archivo por código lee 1-2 KB en vez
de rebuscar en el documento entero. `docs/req/INDICE.md` lista código, título y archivo.

docs/req/ es un derivado: no se edita a mano. Se regenera tras `exportar_proteus.py`, y un test lo
comprueba (`--comprobar` hace lo mismo desde la línea de órdenes) para que no quede desfasado.
"""

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CODIGO = r"[A-Z]{2,6}-\d{3}"
AVISO = "Generado por `scripts/dividir_requisitos.py` desde `docs/requisitos.md`. No editar a mano."


def dividir(texto: str) -> dict[str, str]:
    """Un archivo por caso de uso (### CU-nnn) y por requisito o regla (- **CÓDIGO · …**: …)."""
    lineas = texto.replace("\r\n", "\n").split("\n")
    elementos: dict[str, tuple[str, str]] = {}  # código → (título, contenido)
    i = 0
    while i < len(lineas):
        caso = re.match(rf"### ({CODIGO}) · (.+)", lineas[i])
        regla = re.match(rf"- \*\*({CODIGO}) · (.+?)\*\*: ?(.*)", lineas[i])
        if caso:
            j = i + 1
            while j < len(lineas) and not lineas[j].startswith(("## ", "### ")):
                j += 1
            titulo = re.sub(r"\s*\*\(.*\)\*$", "", caso.group(2)).strip()
            elementos[caso.group(1)] = (titulo, "\n".join(lineas[i:j]).rstrip("\n") + "\n")
            i = j
        elif regla:
            j = i + 1
            while j < len(lineas) and lineas[j].startswith("  "):
                j += 1
            cuerpo = " ".join([regla.group(3), *(x.strip() for x in lineas[i + 1 : j])]).strip()
            contenido = f"# {regla.group(1)} · {regla.group(2)}\n\n{cuerpo}\n"
            elementos[regla.group(1)] = (regla.group(2), contenido)
            i = j
        else:
            i += 1

    archivos = {f"{codigo}.md": contenido for codigo, (_, contenido) in elementos.items()}
    filas = [f"| {c} | {t} | [{c}.md]({c}.md) |" for c, (t, _) in sorted(elementos.items())]
    archivos["INDICE.md"] = (
        "# Índice de requisitos\n\n"
        f"{AVISO}\n\n"
        "Lee solo el archivo del caso de uso de tu funcionalidad y los de las reglas que cita.\n\n"
        "| Código | Título | Archivo |\n|---|---|---|\n" + "\n".join(filas) + "\n"
    )
    return archivos


def problemas(raiz: Path = RAIZ) -> list[str]:
    """Diferencias entre lo que daría `dividir` y lo que hay en docs/req/ (vacía si está al día)."""
    esperado = dividir((raiz / "docs" / "requisitos.md").read_text(encoding="utf-8"))
    destino = raiz / "docs" / "req"
    hay = {}
    if destino.exists():
        hay = {p.name: p.read_text(encoding="utf-8") for p in destino.glob("*.md")}
    errores = [f"falta o difiere: {n}" for n, c in esperado.items() if hay.get(n) != c]
    errores += [f"sobra: {n}" for n in hay if n not in esperado]
    return errores


def escribir(raiz: Path = RAIZ) -> int:
    esperado = dividir((raiz / "docs" / "requisitos.md").read_text(encoding="utf-8"))
    destino = raiz / "docs" / "req"
    destino.mkdir(parents=True, exist_ok=True)
    for viejo in destino.glob("*.md"):
        if viejo.name not in esperado:
            viejo.unlink()
    for nombre, contenido in esperado.items():
        (destino / nombre).write_bytes(contenido.encode("utf-8"))
    return len(esperado)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if "--comprobar" in sys.argv[1:]:
        errores = problemas()
        if errores:
            print("docs/req/ está desfasado respecto a docs/requisitos.md:")
            print("\n".join(f"  - {e}" for e in errores[:10]))
            print("Ejecuta: uv run python scripts/dividir_requisitos.py")
            return 1
        print("docs/req/ al día")
        return 0
    print(f"docs/req/: {escribir()} archivos generados")
    return 0


if __name__ == "__main__":
    sys.exit(main())
