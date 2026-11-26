"""Modo autónomo: implementa las N siguientes funcionalidades sin intervención humana.

Uso: uv run python scripts/autonomo.py N [opciones]      (ver --help)

Por cada funcionalidad abre una sesión nueva de `claude -p` (contexto limpio; la continuidad la da
PROGRESS.md) con las reglas de `.claude/commands/siguiente-auto.md`: el agente decide las dudas,
escribe su plan y lo da por aprobado. El script comprueba cada resultado antes de seguir:

  1. no hay un bloqueo declarado en PROGRESS.md;
  2. la funcionalidad esperada (y solo esa) está en `passes: true`;
  3. `make check` en verde;
  4. el agente dejó su mensaje de commit.

y entonces hace él mismo el commit (con el hook pre-commit, nunca `--no-verify`) y comprueba el
cierre con `scripts/check-handoff.sh`. El agente NO puede hacer `git add`, `git commit` ni
`git push`: las reglas «preguntar» de `.claude/settings.json` no se pueden contestar sin interfaz y
no se saltan. Si algo falla se reintenta una vez con el motivo; si vuelve a fallar, el script se
detiene y deja el árbol como está. El `git push` lo hace siempre el humano.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Protocol

RAIZ = Path(__file__).resolve().parent.parent
COMANDO_AUTO = Path(".claude") / "commands" / "siguiente-auto.md"
MENSAJE_COMMIT = Path("var") / "autonomo" / "commit-msg.txt"
TRAILER = "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"

# Lo que el agente puede ejecutar. Sin git add/commit/push ni uv add: las reglas «preguntar» y
# «denegar» de .claude/settings.json siguen mandando, y el commit lo hace este script.
PERMITIDO = [
    "Bash(uv run *)",
    "Bash(make *)",
    "Bash(bash scripts/*)",
    "Bash(git status*)",
    "Bash(git diff*)",
    "Bash(git log*)",
    "Bash(git show*)",
    "Bash(ls*)",
    "Bash(mkdir -p *)",
    "Bash(curl -sS -f -L -o static/*)",  # iconos y recursos del Figma
    "mcp__claude_ai_Figma",
    "Skill",
    "Agent",
]
PROHIBIDO = [
    "Bash(git add*)",
    "Bash(git commit*)",
    "Bash(git push*)",
    "Bash(git reset*)",
    "Bash(uv add*)",
    "Bash(uv remove*)",
]


@dataclass
class ResultadoAgente:
    codigo: int
    coste_usd: float = 0.0
    tiempo_agotado: bool = False


@dataclass
class ResultadoFuncionalidad:
    id: str
    ok: bool
    motivo: str = ""
    commit: str = ""
    minutos: float = 0.0
    coste_usd: float = 0.0
    intentos: int = 1


class Entorno(Protocol):
    """Lo que el orquestador necesita del exterior (así se prueba sin lanzar `claude` de verdad)."""

    def correr(self, cmd: Sequence[str]) -> tuple[int, str]: ...

    def agente(
        self, cmd: Sequence[str], prompt: str, log: Path, segundos: int
    ) -> ResultadoAgente: ...


# --- Funciones puras --------------------------------------------------------------------------


def leer_features(raiz: Path) -> list[dict[str, object]]:
    datos: list[dict[str, object]] = json.loads(
        (raiz / "feature_list.json").read_text(encoding="utf-8")
    )
    return datos


def pendientes(features: list[dict[str, object]]) -> list[str]:
    """Ids con `passes: false`, en el orden del contrato."""
    return [str(f["id"]) for f in features if not f["passes"]]


def cerradas(features: list[dict[str, object]]) -> int:
    return sum(1 for f in features if f["passes"])


def bloqueo(progress: str) -> str | None:
    """El texto de «Bloqueos» de PROGRESS.md, o None si dice «ninguno»."""
    m = re.search(r"^- \*\*Bloqueos:\*\*(.*?)(?=^- \*\*|^## )", progress, re.S | re.M)
    texto = " ".join(m.group(1).split()) if m else ""
    return None if not texto or texto.lower().startswith("ninguno") else texto


def construir_comando(
    claude: str, modelo: str | None = None, presupuesto: float | None = None
) -> list[str]:
    """La orden de `claude`: sin interfaz, edición permitida y solo las herramientas permitidas."""
    cmd = [
        claude,
        "-p",
        "--output-format",
        "stream-json",
        "--verbose",
        "--permission-mode",
        "acceptEdits",
        "--allowedTools",
        *PERMITIDO,
        "--disallowedTools",
        *PROHIBIDO,
    ]
    if modelo:
        cmd += ["--model", modelo]
    if presupuesto:
        cmd += ["--max-budget-usd", str(presupuesto)]
    return cmd


def construir_prompt(raiz: Path, feature_id: str, n: int, total: int, fallo: str | None) -> str:
    """Instrucciones de siguiente-auto.md (sin su cabecera) precedidas de la funcionalidad."""
    texto = (raiz / COMANDO_AUTO).read_text(encoding="utf-8")
    cuerpo = re.sub(r"\A---\n.*?\n---\n", "", texto, flags=re.S)
    cabecera = f"FUNCIONALIDAD: {feature_id}  ({n} de {total} de esta tanda)\n\n"
    if fallo:
        cabecera += (
            "REINTENTO. Ya trabajaste en esta funcionalidad y el script de control detectó un "
            f"problema al verificarla:\n\n{fallo[-3000:]}\n\n"
            "Corrígelo (el estado del repo es el que dejaste) y repite el cierre. No empieces de "
            "cero ni rehagas lo que ya está bien.\n\n"
        )
    return cabecera + cuerpo


def mensaje_final(raiz: Path) -> str:
    """El mensaje de commit del agente más la línea de coautoría."""
    base = (raiz / MENSAJE_COMMIT).read_text(encoding="utf-8").strip()
    return f"{base}\n\n{TRAILER}\n"


# --- Orquestación -----------------------------------------------------------------------------


def verificar_y_confirmar(
    env: Entorno, raiz: Path, feature_id: str, antes: int
) -> tuple[str | None, bool, str]:
    """Comprueba lo que dejó el agente y hace el commit.

    Devuelve (motivo del fallo | None, ¿se puede reintentar?, hash del commit).
    """
    progress = (raiz / "PROGRESS.md").read_text(encoding="utf-8")
    if (b := bloqueo(progress)) is not None:
        return f"Bloqueo declarado en PROGRESS.md: {b}", False, ""

    features = leer_features(raiz)
    estado = {str(f["id"]): bool(f["passes"]) for f in features}
    if not estado.get(feature_id) or cerradas(features) != antes + 1:
        return (
            f"`{feature_id}` no quedó en passes: true, o cambió otra funcionalidad "
            f"(cerradas: {cerradas(features)}, esperadas: {antes + 1}).",
            True,
            "",
        )

    codigo, salida = env.correr(["uv", "run", "python", "scripts/tasks.py", "check"])
    if codigo != 0:
        return f"`check` falla:\n{salida[-2000:]}", True, ""

    if not (raiz / MENSAJE_COMMIT).exists() or not (raiz / MENSAJE_COMMIT).read_text().strip():
        return f"Falta el mensaje de commit en {MENSAJE_COMMIT.as_posix()}.", True, ""

    final = raiz / "var" / "autonomo" / "commit-final.txt"
    final.write_text(mensaje_final(raiz), encoding="utf-8")
    env.correr(["git", "add", "-A"])
    codigo, salida = env.correr(["git", "commit", "-F", str(final)])
    if codigo != 0:
        return (
            f"`git commit` falló (hook pre-commit o nada que confirmar):\n{salida[-2000:]}",
            True,
            "",
        )
    _, commit = env.correr(["git", "rev-parse", "--short", "HEAD"])

    codigo, salida = env.correr(["bash", "scripts/check-handoff.sh"])
    if codigo != 0 or "Cierre completo" not in salida:
        return (
            f"`check-handoff.sh` no da «Cierre completo»:\n{salida[-1500:]}",
            True,
            commit.strip(),
        )
    return None, False, commit.strip()


def hacer_funcionalidad(
    env: Entorno,
    raiz: Path,
    feature_id: str,
    n: int,
    total: int,
    carpeta: Path,
    comando: Sequence[str],
    segundos: int,
    reintentos: int,
) -> ResultadoFuncionalidad:
    antes = cerradas(leer_features(raiz))
    inicio = time.monotonic()
    resultado = ResultadoFuncionalidad(feature_id, ok=False)
    fallo: str | None = None
    for intento in range(reintentos + 1):
        resultado.intentos = intento + 1
        (raiz / MENSAJE_COMMIT).parent.mkdir(parents=True, exist_ok=True)
        (raiz / MENSAJE_COMMIT).unlink(missing_ok=True)
        log = carpeta / f"{n:02d}-{feature_id}-intento{intento + 1}.log"
        agente = env.agente(
            comando, construir_prompt(raiz, feature_id, n, total, fallo), log, segundos
        )
        resultado.coste_usd += agente.coste_usd
        if agente.tiempo_agotado:
            resultado.motivo = f"Tiempo agotado ({segundos // 60} min) con la sesión de `claude`."
            break
        if agente.codigo != 0:
            fallo, reintentable, commit = f"`claude` terminó con código {agente.codigo}.", True, ""
        else:
            fallo, reintentable, commit = verificar_y_confirmar(env, raiz, feature_id, antes)
        if fallo is None:
            resultado.ok, resultado.commit = True, commit
            break
        resultado.motivo = fallo
        if not reintentable:
            break
    resultado.minutos = (time.monotonic() - inicio) / 60
    return resultado


def resumen(resultados: list[ResultadoFuncionalidad], pedidas: int, rama: str, inicio: str) -> str:
    lineas = [
        f"# Modo autónomo · {inicio}",
        "",
        f"Rama: `{rama}` · funcionalidades pedidas: {pedidas} · cerradas: "
        f"{sum(1 for r in resultados if r.ok)}",
        "",
        "| Funcionalidad | Resultado | Commit | Minutos | Intentos | Coste (USD) |",
        "|---|---|---|---|---|---|",
    ]
    for r in resultados:
        estado = "cerrada" if r.ok else "**detenida**"
        lineas.append(
            f"| `{r.id}` | {estado} | {r.commit or '—'} | {r.minutos:.0f} | {r.intentos} "
            f"| {r.coste_usd:.2f} |"
        )
    fallida = next((r for r in resultados if not r.ok), None)
    if fallida:
        lineas += ["", f"## Por qué se detuvo en `{fallida.id}`", "", fallida.motivo]
    lineas += [
        "",
        "## Qué revisar",
        "",
        "- `docs/plans/auto/`: las decisiones que el agente tomó sin confirmación (una por duda).",
        "- «Preguntas para el equipo» y «Decisiones vigentes» de PROGRESS.md.",
        f"- `git log {rama}` y `git diff main...{rama}`.",
        "- El `git push` lo haces tú.",
    ]
    return "\n".join(lineas) + "\n"


# --- Entorno real -----------------------------------------------------------------------------


def _bash() -> str:
    git_bash = (
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Git" / "bin" / "bash.exe"
    )
    return str(git_bash) if git_bash.exists() else (shutil.which("bash") or "bash")


def _matar(proc: subprocess.Popen[str]) -> None:
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        proc.kill()


def _resumir_evento(linea: str) -> tuple[str | None, float]:
    """De una línea de `stream-json`: (texto breve de progreso | None, coste si es el resultado)."""
    try:
        ev = json.loads(linea)
    except ValueError:
        return None, 0.0
    if ev.get("type") == "result":
        return None, float(ev.get("total_cost_usd") or 0.0)
    if ev.get("type") == "assistant":
        for parte in ev.get("message", {}).get("content", []):
            if parte.get("type") == "tool_use":
                datos = parte.get("input", {})
                detalle = datos.get("command") or datos.get("file_path") or datos.get("description")
                return f"  · {parte.get('name')}: {str(detalle or '')[:90]}", 0.0
    return None, 0.0


class EntornoReal:
    def __init__(self, raiz: Path) -> None:
        self.raiz = raiz

    def correr(self, cmd: Sequence[str]) -> tuple[int, str]:
        orden = [_bash() if c == "bash" else c for c in cmd]
        r = subprocess.run(
            orden, cwd=self.raiz, capture_output=True, text=True, encoding="utf-8", errors="replace"
        )
        return r.returncode, (r.stdout or "") + (r.stderr or "")

    def agente(self, cmd: Sequence[str], prompt: str, log: Path, segundos: int) -> ResultadoAgente:
        log.parent.mkdir(parents=True, exist_ok=True)
        coste = 0.0
        proc = subprocess.Popen(
            list(cmd),
            cwd=self.raiz,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

        def leer() -> None:
            nonlocal coste
            assert proc.stdout is not None
            with log.open("w", encoding="utf-8") as f:
                for linea in proc.stdout:
                    f.write(linea)
                    breve, c = _resumir_evento(linea)
                    coste += c
                    if breve:
                        print(breve, flush=True)

        hilo = threading.Thread(target=leer, daemon=True)
        hilo.start()
        assert proc.stdin is not None
        proc.stdin.write(prompt)
        proc.stdin.close()
        try:
            codigo = proc.wait(timeout=segundos)
        except subprocess.TimeoutExpired:
            _matar(proc)
            hilo.join(timeout=5)
            return ResultadoAgente(-1, coste, tiempo_agotado=True)
        hilo.join(timeout=10)
        return ResultadoAgente(codigo, coste)


# --- Programa ---------------------------------------------------------------------------------


@dataclass
class Opciones:
    n: int
    dry_run: bool = False
    comprobar: bool = False
    modelo: str | None = None
    minutos: int = 120
    reintentos: int = 1
    presupuesto: float | None = None
    rama_actual: bool = False
    claude: str = field(default_factory=lambda: shutil.which("claude") or "claude")


def parsear(argv: Sequence[str]) -> Opciones:
    p = argparse.ArgumentParser(
        description="Implementa las N siguientes funcionalidades de feature_list.json.",
    )
    p.add_argument(
        "n", type=int, help="cuántas funcionalidades implementar (las primeras con passes: false)"
    )
    p.add_argument(
        "--dry-run", action="store_true", help="muestra qué haría y sale, sin tocar nada"
    )
    p.add_argument(
        "--comprobar", action="store_true", help="prueba barata de `claude -p` en este repo y sale"
    )
    p.add_argument("--modelo", help="modelo de claude (por defecto, el de tu configuración)")
    p.add_argument("--minutos", type=int, default=120, help="tiempo máximo por funcionalidad (120)")
    p.add_argument(
        "--reintentos", type=int, default=1, help="reintentos si falla la verificación (1)"
    )
    p.add_argument("--presupuesto-usd", type=float, help="tope de gasto por sesión de claude")
    p.add_argument("--en-rama-actual", action="store_true", help="no crear la rama autonomo/...")
    p.add_argument("--claude", help="ruta del ejecutable de claude")
    a = p.parse_args(argv)
    if a.n < 1:
        p.error("N debe ser al menos 1")
    return Opciones(
        n=a.n,
        dry_run=a.dry_run,
        comprobar=a.comprobar,
        modelo=a.modelo,
        minutos=a.minutos,
        reintentos=a.reintentos,
        presupuesto=a.presupuesto_usd,
        rama_actual=a.en_rama_actual,
        claude=a.claude or shutil.which("claude") or "claude",
    )


def ejecutar(op: Opciones, env: Entorno, raiz: Path, ahora: datetime | None = None) -> int:
    ahora = ahora or datetime.now()
    sello = ahora.strftime("%Y-%m-%d-%H%M")
    features = leer_features(raiz)
    cola = pendientes(features)[: op.n]
    if not cola:
        print("No quedan funcionalidades con passes: false.")
        return 0
    if len(cola) < op.n:
        print(f"Aviso: pediste {op.n} y solo quedan {len(cola)}; se harán esas.")
    comando = construir_comando(op.claude, op.modelo, op.presupuesto)
    carpeta = raiz / "var" / "autonomo" / sello
    rama = f"autonomo/{sello}"

    print(f"Modo autónomo · {len(cola)} funcionalidad(es): {', '.join(cola)}")
    if op.dry_run:
        print(f"Rama: {rama if not op.rama_actual else '(la actual)'}\nLogs: {carpeta}")
        print("Orden de claude (el mensaje va por la entrada estándar):")
        print("  " + " ".join(comando))
        return 0

    codigo, salida = env.correr(["git", "status", "--porcelain"])
    if salida.strip():
        print("El árbol de trabajo no está limpio: haz commit o stash antes.\n" + salida)
        return 2
    codigo, salida = env.correr(["uv", "run", "python", "scripts/tasks.py", "check"])
    if codigo != 0:
        print("`check` no está en verde antes de empezar:\n" + salida[-1500:])
        return 2
    b = bloqueo((raiz / "PROGRESS.md").read_text(encoding="utf-8"))
    if b:
        print(f"PROGRESS.md declara un bloqueo: {b}")
        return 2

    if not op.rama_actual:
        codigo, salida = env.correr(["git", "switch", "-c", rama])
        if codigo != 0:
            print("No se pudo crear la rama:\n" + salida)
            return 2
    else:
        _, rama = env.correr(["git", "branch", "--show-current"])
        rama = rama.strip()

    resultados: list[ResultadoFuncionalidad] = []
    for i, feature_id in enumerate(cola, 1):
        print(f"\n=== [{i}/{len(cola)}] {feature_id} ===", flush=True)
        r = hacer_funcionalidad(
            env, raiz, feature_id, i, len(cola), carpeta, comando, op.minutos * 60, op.reintentos
        )
        resultados.append(r)
        print(
            f"{'OK' if r.ok else 'DETENIDA'}: {feature_id} · {r.minutos:.0f} min · "
            f"{r.coste_usd:.2f} USD · commit {r.commit or '—'}",
            flush=True,
        )
        if not r.ok:
            print(r.motivo)
            break

    carpeta.mkdir(parents=True, exist_ok=True)
    texto = resumen(resultados, len(cola), rama, sello)
    (carpeta / "resumen.md").write_text(texto, encoding="utf-8")
    print(f"\nResumen: {carpeta / 'resumen.md'}")
    return 0 if all(r.ok for r in resultados) and len(resultados) == len(cola) else 1


def comprobar(op: Opciones, env: Entorno, raiz: Path) -> int:
    """Prueba barata: ¿`claude -p` funciona en este repo (confianza, permisos, hooks)?"""
    cmd = construir_comando(op.claude, op.modelo or "haiku")
    prompt = (
        "Ejecuta `uv run python scripts/check_progress.py` y responde en una línea: OK si la "
        "salida empieza por «PROGRESS.md OK», o FALLO y la salida si no. No hagas nada más."
    )
    log = raiz / "var" / "autonomo" / "comprobacion.log"
    r = env.agente(cmd, prompt, log, 180)
    ok = r.codigo == 0 and "OK" in log.read_text(encoding="utf-8", errors="replace")
    estado = "correcta" if ok else "FALLÓ"
    print(f"Comprobación: {estado} (código {r.codigo}, {r.coste_usd:.3f} USD). Log: {log}")
    return 0 if ok else 1


def main() -> int:
    reconf = getattr(sys.stdout, "reconfigure", None)
    if reconf:
        reconf(encoding="utf-8")
    op = parsear(sys.argv[1:])
    env = EntornoReal(RAIZ)
    if op.comprobar:
        return comprobar(op, env, RAIZ)
    return ejecutar(op, env, RAIZ)


if __name__ == "__main__":
    sys.exit(main())
