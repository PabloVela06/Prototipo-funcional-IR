"""Datos de demostración (`make seed`).

Todavía no hay modelos: los datos de demostración se crean junto con la funcionalidad `ent-01`
(ver docs/arquitectura.md). Hasta entonces, este comando solo informa y no falla.
"""

import sys

MENSAJE = "Aún no hay datos de demostración: se añaden con la funcionalidad ent-01.\n"


def main() -> int:
    sys.stdout.buffer.write(MENSAJE.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
