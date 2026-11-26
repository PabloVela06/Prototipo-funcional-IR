"""Modo autónomo (scripts/autonomo.py): el orquestador se prueba con un entorno simulado, sin lanzar
`claude` ni tocar git de verdad."""

import importlib.util
import json
import shutil
import sys
from collections.abc import Callable, Sequence
from datetime import datetime
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("autonomo", RAIZ / "scripts" / "autonomo.py")
assert _spec is not None and _spec.loader is not None
autonomo = importlib.util.module_from_spec(_spec)
sys.modules["autonomo"] = autonomo
_spec.loader.exec_module(autonomo)

AHORA = datetime(2026, 11, 26, 21, 30)
PROGRESS_LIMPIO = (
    "## Estado actual\n\n- **En curso:** nada.\n- **Bloqueos:** ninguno.\n- **Otra:** x\n"
)


def _features(*cerradas: str) -> list[dict[str, object]]:
    return [
        {"id": i, "description": i, "steps": ["paso"], "passes": i in cerradas}
        for i in ["a-01", "b-01", "c-01"]
    ]


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """Un «repo» mínimo con el contrato, PROGRESS.md y el comando autónomo real."""
    (tmp_path / "feature_list.json").write_text(json.dumps(_features()), encoding="utf-8")
    (tmp_path / "PROGRESS.md").write_text(PROGRESS_LIMPIO, encoding="utf-8")
    destino = tmp_path / ".claude" / "commands"
    destino.mkdir(parents=True)
    shutil.copy(RAIZ / ".claude" / "commands" / "siguiente-auto.md", destino)
    return tmp_path


Accion = Callable[[Path, str, int], None]


def _cierra(raiz: Path, feature: str, _llamada: int) -> None:
    """Lo que hace un agente correcto: passes: true solo en su funcionalidad y deja el mensaje."""
    datos = json.loads((raiz / "feature_list.json").read_text(encoding="utf-8"))
    for f in datos:
        if f["id"] == feature:
            f["passes"] = True
    (raiz / "feature_list.json").write_text(json.dumps(datos), encoding="utf-8")
    (raiz / "var" / "autonomo").mkdir(parents=True, exist_ok=True)
    (raiz / "var" / "autonomo" / "commit-msg.txt").write_text(
        f"{feature}: hecho (CU-001)\n\nDecisiones sin confirmar: ver el plan.", encoding="utf-8"
    )


class Falso:
    """Entorno simulado: registra las órdenes y contesta lo que se le programe."""

    def __init__(self, raiz: Path, accion: Accion = _cierra) -> None:
        self.raiz = raiz
        self.accion = accion
        self.comandos: list[list[str]] = []
        self.prompts: list[str] = []
        self.mensajes_commit: list[str] = []
        self.sucio = False
        self.check_falla: set[int] = set()  # números de llamada a `check` que fallan (1, 2…)
        self._checks = 0
        self.tiempo_agotado = False
        self.codigo_agente = 0

    def correr(self, cmd: Sequence[str]) -> tuple[int, str]:
        self.comandos.append(list(cmd))
        if list(cmd[:3]) == ["git", "status", "--porcelain"]:
            return 0, " M app/x.py\n" if self.sucio else ""
        if "tasks.py" in " ".join(cmd) and cmd[-1] == "check":
            self._checks += 1
            return (1, "FALLO simulado") if self._checks in self.check_falla else (0, "ok")
        if list(cmd[:2]) == ["git", "commit"]:
            self.mensajes_commit.append(Path(cmd[-1]).read_text(encoding="utf-8"))
            return 0, ""
        if list(cmd[:3]) == ["git", "rev-parse", "--short"]:
            return 0, "abc1234\n"
        if cmd[-1].endswith("check-handoff.sh"):
            return 0, "Cierre completo\n"
        return 0, ""

    def agente(self, cmd: Sequence[str], prompt: str, log: Path, segundos: int):  # type: ignore[no-untyped-def]
        self.prompts.append(prompt)
        feature = prompt.split("FUNCIONALIDAD: ")[1].split()[0]
        if not self.tiempo_agotado and self.codigo_agente == 0:
            self.accion(self.raiz, feature, len(self.prompts))
        return autonomo.ResultadoAgente(
            -1 if self.tiempo_agotado else self.codigo_agente, 0.5, self.tiempo_agotado
        )


def _op(n: int, **kw: object):  # type: ignore[no-untyped-def]
    return autonomo.Opciones(n=n, claude="claude", **kw)


def _ejecutar(raiz: Path, env: Falso, n: int, **kw: object) -> int:
    return int(autonomo.ejecutar(_op(n, **kw), env, raiz, AHORA))


def _cerradas(raiz: Path) -> list[str]:
    datos = json.loads((raiz / "feature_list.json").read_text(encoding="utf-8"))
    return [f["id"] for f in datos if f["passes"]]


# --- Funciones puras --------------------------------------------------------------------------


def test_pendientes_respeta_el_orden_del_contrato() -> None:
    """La cola son los ids con passes: false, en el orden de feature_list.json."""
    f = _features("b-01")
    assert autonomo.pendientes(f) == ["a-01", "c-01"]
    assert autonomo.cerradas(f) == 1


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("- **Bloqueos:** ninguno.\n- **Otra:** x", None),
        ("- **Bloqueos:** Ninguno\n", None),
        ("- **Bloqueos:** falta `uv add apscheduler` (alert-04).\n- **Otra:** x", "falta `uv add"),
        ("- **Bloqueos:**\n  1. Algo roto.\n- **Otra:** x", "1. Algo roto."),
        ("sin la línea", None),
    ],
)
def test_bloqueo_se_lee_de_progress(texto: str, esperado: str | None) -> None:
    """«Bloqueos: ninguno» no es un bloqueo; cualquier otro texto sí."""
    b = autonomo.bloqueo(texto)
    assert (b is None) if esperado is None else (b is not None and b.startswith(esperado))


def test_el_agente_nunca_recibe_permisos_de_git_para_confirmar() -> None:
    """Seguridad: ni git add/commit/push ni uv add entre lo permitido; el modo de permisos no se
    salta (sin --dangerously-skip-permissions) y push, commit y add están prohibidos."""
    cmd = autonomo.construir_comando("claude", "haiku", 5.0)
    permitido = cmd[cmd.index("--allowedTools") + 1 : cmd.index("--disallowedTools")]
    prohibido = cmd[cmd.index("--disallowedTools") + 1 : cmd.index("--model")]
    for peligro in ["git add", "git commit", "git push", "uv add"]:
        assert not any(peligro in p for p in permitido), peligro
        assert any(peligro in p for p in prohibido), peligro
    assert "--dangerously-skip-permissions" not in cmd
    assert cmd[cmd.index("--permission-mode") + 1] == "acceptEdits"
    assert cmd[cmd.index("--model") + 1] == "haiku"
    assert cmd[cmd.index("--max-budget-usd") + 1] == "5.0"


def test_el_prompt_lleva_la_funcionalidad_y_las_reglas_sin_cabecera(repo: Path) -> None:
    """El mensaje empieza por la funcionalidad y trae el cuerpo de siguiente-auto.md sin su
    cabecera YAML; un reintento añade el motivo del fallo."""
    p = autonomo.construir_prompt(repo, "b-01", 2, 3, None)
    assert p.startswith("FUNCIONALIDAD: b-01  (2 de 3 de esta tanda)")
    assert "MODO AUTÓNOMO" in p
    assert "allowed-tools" not in p
    r = autonomo.construir_prompt(repo, "b-01", 2, 3, "`check` falla: boom")
    assert "REINTENTO" in r and "`check` falla: boom" in r


def test_el_mensaje_de_commit_lleva_la_coautoria(repo: Path) -> None:
    """El script añade la línea Co-Authored-By; el agente no la escribe."""
    (repo / "var" / "autonomo").mkdir(parents=True)
    (repo / "var" / "autonomo" / "commit-msg.txt").write_text("a-01: hecho\n", encoding="utf-8")
    assert autonomo.mensaje_final(repo).endswith(f"\n\n{autonomo.TRAILER}\n")


# --- Orquestación -----------------------------------------------------------------------------


def test_implementa_las_n_funcionalidades_y_hace_un_commit_por_cada_una(repo: Path) -> None:
    """N=2 → abre una sesión por funcionalidad, cierra a-01 y b-01 (no c-01), verifica antes de
    confirmar y hace dos commits con la coautoría."""
    env = Falso(repo)
    assert _ejecutar(repo, env, 2) == 0
    assert _cerradas(repo) == ["a-01", "b-01"]
    assert len(env.prompts) == 2
    assert [m.splitlines()[0] for m in env.mensajes_commit] == [
        "a-01: hecho (CU-001)",
        "b-01: hecho (CU-001)",
    ]
    assert all(autonomo.TRAILER in m for m in env.mensajes_commit)
    resumen = (repo / "var" / "autonomo" / "2026-11-26-2130" / "resumen.md").read_text("utf-8")
    assert "`a-01` | cerrada" in resumen and "`b-01` | cerrada" in resumen


def test_nunca_se_salta_el_hook_ni_hace_push(repo: Path) -> None:
    """Ninguna orden del script lleva --no-verify, -n ni push; el check va antes del commit y el
    cierre se comprueba después."""
    env = Falso(repo)
    _ejecutar(repo, env, 1)
    texto = [" ".join(c) for c in env.comandos]
    assert not any("push" in c or "--no-verify" in c or " -n" in c for c in texto)
    orden = [i for i, c in enumerate(texto) if "tasks.py check" in c or "git commit" in c]
    assert "tasks.py check" in texto[orden[-2]] and "git commit" in texto[orden[-1]]
    assert "check-handoff.sh" in texto[-1]


def test_trabaja_en_una_rama_propia_salvo_que_se_pida_lo_contrario(repo: Path) -> None:
    """Por defecto crea autonomo/AAAA-MM-DD-HHMM; con --en-rama-actual no crea ninguna."""
    env = Falso(repo)
    _ejecutar(repo, env, 1)
    assert ["git", "switch", "-c", "autonomo/2026-11-26-2130"] in env.comandos
    otro = Falso(repo)
    _ejecutar(repo, otro, 1, rama_actual=True)
    assert not any(c[:2] == ["git", "switch"] for c in otro.comandos)


def test_si_piden_mas_de_las_que_quedan_hace_las_que_quedan(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """N=5 con 3 pendientes → avisa y hace las 3."""
    assert _ejecutar(repo, Falso(repo), 5) == 0
    assert _cerradas(repo) == ["a-01", "b-01", "c-01"]
    assert "solo quedan 3" in capsys.readouterr().out


def test_sin_pendientes_no_hace_nada(repo: Path) -> None:
    """Con todo cerrado sale sin lanzar al agente."""
    (repo / "feature_list.json").write_text(
        json.dumps(_features("a-01", "b-01", "c-01")), encoding="utf-8"
    )
    env = Falso(repo)
    assert _ejecutar(repo, env, 2) == 0
    assert env.prompts == []


def test_dry_run_no_lanza_nada_ni_toca_nada(repo: Path) -> None:
    """--dry-run enseña el plan y la orden, y no ejecuta ninguna orden ni crea ramas."""
    env = Falso(repo)
    assert _ejecutar(repo, env, 2, dry_run=True) == 0
    assert env.comandos == [] and env.prompts == []


def test_no_empieza_con_el_arbol_sucio(repo: Path) -> None:
    """Con cambios sin confirmar el script no lanza al agente (código 2)."""
    env = Falso(repo)
    env.sucio = True
    assert _ejecutar(repo, env, 1) == 2
    assert env.prompts == []


def test_no_empieza_si_check_no_esta_en_verde(repo: Path) -> None:
    """Un `check` en rojo antes de empezar impide arrancar (código 2)."""
    env = Falso(repo)
    env.check_falla = {1}
    assert _ejecutar(repo, env, 1) == 2
    assert env.prompts == []


def test_no_empieza_si_progress_declara_un_bloqueo(repo: Path) -> None:
    """Un bloqueo previo en PROGRESS.md impide arrancar (código 2)."""
    (repo / "PROGRESS.md").write_text("- **Bloqueos:** falta algo.\n- **Otra:** x\n", "utf-8")
    env = Falso(repo)
    assert _ejecutar(repo, env, 1) == 2
    assert env.prompts == []


def test_un_fallo_se_reintenta_una_vez_con_el_motivo(repo: Path) -> None:
    """Si `check` falla tras la sesión, se relanza con el motivo y, al corregirse, continúa."""
    env = Falso(repo)
    env.check_falla = {2}  # 1.ª llamada: previa; 2.ª: tras el primer intento
    assert _ejecutar(repo, env, 1) == 0
    assert len(env.prompts) == 2
    assert "REINTENTO" in env.prompts[1] and "`check` falla" in env.prompts[1]
    assert _cerradas(repo) == ["a-01"]


def test_si_el_reintento_tambien_falla_se_detiene_y_no_sigue(repo: Path) -> None:
    """Un agente que no cierra la funcionalidad → 2 sesiones, ningún commit, sin pasar a b-01 y
    resumen con la causa."""
    env = Falso(repo, accion=lambda *_: None)
    assert _ejecutar(repo, env, 2) == 1
    assert len(env.prompts) == 2
    assert env.mensajes_commit == []
    assert _cerradas(repo) == []
    resumen = (repo / "var" / "autonomo" / "2026-11-26-2130" / "resumen.md").read_text("utf-8")
    assert "**detenida**" in resumen and "no quedó en passes: true" in resumen


def test_un_bloqueo_declarado_por_el_agente_detiene_sin_reintentar(repo: Path) -> None:
    """Si el agente escribe un bloqueo (p. ej. necesita una dependencia), el script se detiene a la
    primera: no tiene sentido reintentar."""

    def bloquea(raiz: Path, _f: str, _n: int) -> None:
        (raiz / "PROGRESS.md").write_text(
            "- **Bloqueos:** hace falta `uv add x`.\n- **O:** x\n", "utf-8"
        )

    env = Falso(repo, accion=bloquea)
    assert _ejecutar(repo, env, 3) == 1
    assert len(env.prompts) == 1
    assert env.mensajes_commit == []


def test_cerrar_otra_funcionalidad_a_la_vez_se_rechaza(repo: Path) -> None:
    """El contrato solo admite cerrar la funcionalidad en curso: si el agente pone passes: true a
    otra, la verificación falla y no se confirma nada."""

    def cierra_dos(raiz: Path, feature: str, n: int) -> None:
        _cierra(raiz, feature, n)
        _cierra(raiz, "c-01", n)

    env = Falso(repo, accion=cierra_dos)
    assert _ejecutar(repo, env, 1, reintentos=0) == 1
    assert env.mensajes_commit == []


def test_si_el_agente_olvida_el_mensaje_de_commit_se_reintenta(repo: Path) -> None:
    """Sin var/autonomo/commit-msg.txt no se puede confirmar: se reintenta con ese motivo."""

    def sin_mensaje(raiz: Path, feature: str, n: int) -> None:
        _cierra(raiz, feature, n)
        if n == 1:
            (raiz / "var" / "autonomo" / "commit-msg.txt").unlink()

    env = Falso(repo, accion=sin_mensaje)
    assert _ejecutar(repo, env, 1) == 0
    assert "Falta el mensaje de commit" in env.prompts[1]


def test_tiempo_agotado_detiene_sin_reintentar(repo: Path) -> None:
    """Si la sesión de claude supera el tiempo máximo, se corta y el script se detiene."""
    env = Falso(repo)
    env.tiempo_agotado = True
    assert _ejecutar(repo, env, 1) == 1
    assert len(env.prompts) == 1 and env.mensajes_commit == []


def test_un_error_de_claude_se_reintenta(repo: Path) -> None:
    """Un código de salida distinto de 0 de `claude` cuenta como fallo reintentable."""
    env = Falso(repo)
    env.codigo_agente = 1
    assert _ejecutar(repo, env, 1) == 1
    assert len(env.prompts) == 2
