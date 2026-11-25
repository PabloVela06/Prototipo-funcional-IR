"""Valida feature_list.json (parte de `make check`).

1. Esquema: lista de objetos con exactamente id, description, steps y passes; ids únicos con prefijo
   de área (`area-NN`); al menos un paso por funcionalidad.
2. Contrato: comparado con el último commit (HEAD), no se puede borrar, añadir ni reescribir ninguna
   funcionalidad. Solo puede cambiar `passes`.

Cambiar el contrato a propósito (decisión humana): editar el archivo, ejecutar
`uv run python scripts/check_feature_list.py --permitir-cambios` para validar solo el esquema, y
hacer commit en un commit propio que explique el cambio.
"""

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVO = RAIZ / "feature_list.json"
CLAVES = {"id", "description", "steps", "passes"}
ID = re.compile(r"^[a-z]+-\d{2}$")


def esquema(datos: Any) -> list[str]:
    errores: list[str] = []
    if not isinstance(datos, list):
        return ["el archivo debe ser una lista de funcionalidades"]
    vistos: set[str] = set()
    for i, f in enumerate(datos):
        donde = f"funcionalidad #{i + 1}"
        if not isinstance(f, dict) or set(f) != CLAVES:
            errores.append(f"{donde}: debe tener exactamente las claves {sorted(CLAVES)}")
            continue
        donde = f["id"] if isinstance(f["id"], str) else donde
        if not isinstance(f["id"], str) or not ID.match(f["id"]):
            errores.append(f"{donde}: id con formato 'area-NN' (p. ej. env-01)")
        elif f["id"] in vistos:
            errores.append(f"{donde}: id repetido")
        else:
            vistos.add(f["id"])
        if not isinstance(f["description"], str) or not f["description"].strip():
            errores.append(f"{donde}: description vacía")
        steps = f["steps"]
        if not isinstance(steps, list) or not steps or not all(isinstance(s, str) for s in steps):
            errores.append(f"{donde}: steps debe ser una lista no vacía de textos")
        if not isinstance(f["passes"], bool):
            errores.append(f"{donde}: passes debe ser true o false")
    return errores


def en_head() -> list[dict[str, Any]] | None:
    r = subprocess.run(
        ["git", "show", "HEAD:feature_list.json"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if r.returncode != 0:
        return None  # todavía no hay versión en git
    datos: list[dict[str, Any]] = json.loads(r.stdout)
    return datos


def contrato(actual: list[dict[str, Any]], anterior: list[dict[str, Any]]) -> list[str]:
    errores: list[str] = []
    antes = {f["id"]: f for f in anterior}
    ahora = {f["id"]: f for f in actual}
    for fid in antes.keys() - ahora.keys():
        errores.append(f"{fid}: se ha borrado una funcionalidad")
    for fid in ahora.keys() - antes.keys():
        errores.append(f"{fid}: se ha añadido una funcionalidad")
    for fid in antes.keys() & ahora.keys():
        for campo in ("description", "steps"):
            if antes[fid][campo] != ahora[fid][campo]:
                errores.append(f"{fid}: se ha modificado '{campo}' (solo puede cambiar 'passes')")
    if [f["id"] for f in actual if f["id"] in antes] != [
        f["id"] for f in anterior if f["id"] in ahora
    ]:
        errores.append("se ha cambiado el orden de las funcionalidades")
    return errores


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # consola de Windows (cp1252)
    permitir = "--permitir-cambios" in sys.argv
    try:
        actual = json.loads(ARCHIVO.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print("ERROR feature_list.json: no existe")
        return 1
    except json.JSONDecodeError as e:
        print(f"ERROR feature_list.json: JSON no válido ({e})")
        return 1

    errores = esquema(actual)
    anterior = en_head()
    if not errores and anterior is not None and not permitir:
        errores = contrato(actual, anterior)

    if errores:
        print("ERROR feature_list.json:")
        for e in errores:
            print(f"  - {e}")
        if any("modificado" in e or "borrado" in e or "añadido" in e for e in errores):
            print("  Solo un humano puede cambiar el contrato (ver la cabecera del script).")
        return 1
    hechas = sum(f["passes"] for f in actual)
    print(f"feature_list.json OK: {hechas}/{len(actual)} funcionalidades con passes=true")
    return 0


if __name__ == "__main__":
    sys.exit(main())
