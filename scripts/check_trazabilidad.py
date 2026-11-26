"""Valida la trazabilidad con PROTEUS (parte de `make check` y del pre-commit).

1. Todo código de PROTEUS citado en los tests y en feature_list.json existe en docs/requisitos.md.
   PROTEUS renumera códigos (p. ej. REST-007 pasó a REST-008): una cita a un código que ya no existe
   es una referencia rota, aunque los tests pasen.
2. Toda funcionalidad con "passes": true tiene al menos un test que nombra su id.
"""

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CODIGO = re.compile(r"\b(?:CU|REGN|RQF|RQNF|REST|RINT|RQG|RQI|OBJN|SUBS)-\d{3}\b")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    requisitos = RAIZ / "docs" / "requisitos.md"
    if not requisitos.exists():
        print("ERROR: falta docs/requisitos.md (uv run python scripts/exportar_proteus.py)")
        return 1
    existentes = set(CODIGO.findall(requisitos.read_text(encoding="utf-8")))
    tests = {
        p: p.read_text(encoding="utf-8")
        for p in (RAIZ / "tests").rglob("*.py")
        if "__pycache__" not in p.parts
    }
    contrato = json.loads((RAIZ / "feature_list.json").read_text(encoding="utf-8"))

    errores: list[str] = []
    for p, texto in tests.items():
        for c in sorted(set(CODIGO.findall(texto)) - existentes):
            errores.append(f"{p.relative_to(RAIZ).as_posix()} cita {c}, que no existe en PROTEUS")
    for f in contrato:
        texto = f["description"] + " " + " ".join(f["steps"])
        for c in sorted(set(CODIGO.findall(texto)) - existentes):
            errores.append(f"feature_list.json · {f['id']} cita {c}, que no existe en PROTEUS")
    todo = "\n".join(tests.values())
    for f in contrato:
        if f["passes"] and f["id"] not in todo:
            errores.append(f"{f['id']} tiene passes=true pero ningún test nombra su id")

    if errores:
        print("ERROR trazabilidad:")
        for e in errores:
            print(f"  - {e}")
        print(
            "  Si PROTEUS ha renumerado, regenera docs/ y actualiza las citas"
            " (el contrato, por propuesta)."
        )
        return 1
    print(f"Trazabilidad OK: {len(existentes)} códigos de PROTEUS conocidos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
