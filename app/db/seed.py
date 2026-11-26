"""Datos de demostración (`make seed`).

Todavía no hay modelos: los datos de demostración se crean junto con la funcionalidad `ent-01`
(ver docs/arquitectura.md). Hasta entonces, este comando solo informa y no falla.
"""

import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main() -> int:
    print("Aún no hay datos de demostración: se añaden con la funcionalidad ent-01.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
