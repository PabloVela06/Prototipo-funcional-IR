"""Equivalente al Makefile para Windows sin `make`.

Uso: uv run python scripts/tasks.py <setup|doctor|test|check|e2e|run|seed>
Mantener sincronizado con el Makefile: mismas tareas, mismos comandos.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def _bash() -> str:
    # En Windows, "bash" en el PATH puede ser el de WSL; preferimos Git Bash.
    git_bash = (
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Git" / "bin" / "bash.exe"
    )
    if git_bash.exists():
        return str(git_bash)
    encontrado = shutil.which("bash")
    if not encontrado:
        sys.exit("ERROR: no se encuentra bash. Instala Git for Windows (incluye Git Bash).")
    return encontrado


TAREAS: dict[str, list[list[str]]] = {
    "setup": [[_bash(), "scripts/setup.sh"]],
    "doctor": [[_bash(), "scripts/check-env.sh"]],
    "test": [["uv", "run", "pytest"]],
    "check": [
        ["uv", "run", "ruff", "check", "."],
        ["uv", "run", "ruff", "format", "--check", "."],
        ["uv", "run", "mypy"],
        ["uv", "run", "pytest"],
        ["uv", "run", "python", "scripts/check_feature_list.py"],
        ["uv", "run", "python", "scripts/check_progress.py"],
        ["uv", "run", "python", "scripts/check_trazabilidad.py"],
    ],
    "e2e": [["uv", "run", "pytest", "-m", "e2e", "-p", "no:cacheprovider"]],
    "run": [
        ["uv", "run", "uvicorn", "app.main:crear_app", "--factory", "--reload", "--port", "8000"]
    ],
    "seed": [["uv", "run", "python", "-m", "app.db.seed", "--reset"]],
}


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in TAREAS:
        print(f"Uso: uv run python scripts/tasks.py <{'|'.join(TAREAS)}>")
        return 2
    for cmd in TAREAS[sys.argv[1]]:
        r = subprocess.run(cmd, cwd=RAIZ)
        if r.returncode != 0:
            return r.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
