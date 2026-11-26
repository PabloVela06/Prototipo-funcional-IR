"""Reglas de seguridad del modo autónomo (`/autonomo`): son texto, así que se comprueban aquí."""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
COMANDO = RAIZ / ".claude" / "commands" / "autonomo.md"
AGENTE = RAIZ / ".claude" / "agents" / "implementador.md"
CERRADOR = RAIZ / ".claude" / "agents" / "cerrador.md"
VERIFICADOR = RAIZ / ".claude" / "agents" / "verificador.md"


def _cabecera(ruta: Path) -> dict[str, str]:
    """Las líneas `clave: valor` entre los dos `---` iniciales."""
    texto = ruta.read_text(encoding="utf-8").replace("\r\n", "\n")
    cabecera = texto.split("---\n")[1]
    pares = (linea.split(": ", 1) for linea in cabecera.splitlines() if ": " in linea)
    return {clave: valor for clave, valor in pares}


def test_autonomo_no_puede_hacer_push_ni_reset_ni_anadir_dependencias() -> None:
    """Las herramientas que /autonomo declara no incluyen git push, reset, uv add ni rm."""
    permitido = _cabecera(COMANDO)["allowed-tools"]
    for peligro in ["git reset", "uv add", "uv remove", "--no-verify", "rm "]:
        assert peligro not in permitido, peligro


def test_el_unico_push_permitido_es_el_de_la_rama_autonomo() -> None:
    """El comando solo puede ejecutar `git push -u origin autonomo/*`: nada de `git push*`, de
    otras ramas ni de --force; y exige el argumento `push` y lo prohíbe sobre `main`."""
    permitido = _cabecera(COMANDO)["allowed-tools"]
    assert re.findall(r"Bash\(git push[^)]*\)", permitido) == [
        "Bash(git push -u origin autonomo/*)"
    ]
    assert "--force" not in permitido and "main" not in permitido
    texto = COMANDO.read_text(encoding="utf-8")
    assert "`push`, el segundo (opcional)" in texto and "Sin él, no subes nada" in texto
    assert "Nunca** `--force`" in texto and "(`main` incluida)" in texto


def test_autonomo_declara_lo_que_necesita_para_orquestar_y_confirmar() -> None:
    """Lanza subagentes y los reanuda, y es el único que puede hacer add y commit."""
    permitido = _cabecera(COMANDO)["allowed-tools"]
    for necesario in ["Agent", "SendMessage", "Bash(git add*)", "Bash(git commit*)"]:
        assert necesario in permitido, necesario


def test_autonomo_nunca_se_salta_el_hook_ni_hace_push() -> None:
    """El texto del comando prohíbe --no-verify y git push, y exige el verificador."""
    texto = COMANDO.read_text(encoding="utf-8")
    assert "**Nunca** `--no-verify`" in texto and "`git push`" in texto
    assert "verificador" in texto and "3 rondas" in texto


def test_el_implementador_existe_y_no_puede_confirmar_ni_lanzar_al_verificador() -> None:
    """El subagente se llama implementador, no hace git add/commit y deja el verificador al
    orquestador (un subagente no puede lanzar a otro)."""
    assert _cabecera(AGENTE)["name"] == "implementador"
    texto = AGENTE.read_text(encoding="utf-8")
    assert "**Nunca**" in texto and "`git add`" in texto and "`git commit`" in texto
    assert "**No lances el verificador**" in texto
    assert "ni siquiera `passes`: lo hace el cerrador" in texto
    assert "docs/req/INDICE.md" in texto and "frame `Contenido`" in texto  # ahorro de contexto


def test_el_cerrador_es_barato_y_no_puede_confirmar_ni_ejecutar_tests() -> None:
    """El cerrador usa un modelo pequeño, solo toca `passes` de su funcionalidad y la documentación,
    no hace commit ni ejecuta `check` completo (lo hace el orquestador una vez)."""
    cabecera = _cabecera(CERRADOR)
    assert cabecera["name"] == "cerrador" and cabecera["model"] == "haiku"
    texto = CERRADOR.read_text(encoding="utf-8")
    assert "## Nunca" in texto and "`git commit`" in texto and "`git push`" in texto
    assert "ejecutar `check` completo o `e2e`" in texto
    assert "scripts/archivar_historial.py" in texto and "`passes`" in texto


def test_el_orquestador_cierra_con_el_cerrador_y_no_repite_los_tests() -> None:
    """Medidas de ahorro: el cierre lo hace un cerrador nuevo (no se reanuda al implementador, que
    reprocesaría todo su historial) y la comprobación final es `--quick` (sin repetir `check`)."""
    texto = COMANDO.read_text(encoding="utf-8")
    assert "subagente `cerrador` **nuevo**" in texto
    assert "check-handoff.sh --quick" in texto
    assert _cabecera(VERIFICADOR)["model"] == "sonnet"


def test_claude_md_define_cuando_se_esta_en_modo_autonomo() -> None:
    """Sin el marcador del modo autónomo, el agente sigue preguntando (restricción 1)."""
    texto = (RAIZ / "CLAUDE.md").read_text(encoding="utf-8")
    assert "`/autonomo`" in texto and "MODO AUTÓNOMO ·" in texto
    assert "`/autonomo N push`" in texto
    assert "en cualquier otro caso, pregunta como siempre" in texto
