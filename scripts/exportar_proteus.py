"""Exporta la especificación de PROTEUS a Markdown dentro del repo.

Principio "repo como especificación": lo que no está en el repo no existe para el agente.

Genera:
  docs/requisitos.md  <- ERS (casos de uso, reglas de negocio, requisitos, restricciones, glosario)
  docs/analisis.md    <- Documento de Análisis (modelo de clases, estados, interfaz de usuario)

Uso (con PROTEUS abierto):  uv run python scripts/exportar_proteus.py
Requiere el servidor MCP de PROTEUS en http://127.0.0.1:8731/mcp. Solo lee; no modifica PROTEUS.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import httpx

URL = "http://127.0.0.1:8731/mcp"
RAIZ = Path(__file__).resolve().parent.parent
DOC_ERS = "ers"
DOC_ANALISIS = "MwM7Buw8DVdi"

# Casos de uso fuera del alcance del MVP (ver docs/decisiones/ADR-004-alcance.md)
CU_FUERA = {"CU-016", "CU-017"}
REQ_FUERA = {"RQF-002", "RINT-002", "RINT-003", "RINT-004"}


# --------------------------------------------------------------------------- cliente MCP mínimo
class Proteus:
    def __init__(self) -> None:
        self.http = httpx.Client(
            timeout=120,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
                "MCP-Protocol-Version": "2025-06-18",
            },
        )
        r = self._post(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "exportar_proteus", "version": "1"},
                },
            }
        )
        self.http.headers["mcp-session-id"] = r.headers["mcp-session-id"]
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _post(self, cuerpo: dict[str, Any]) -> httpx.Response:
        r = self.http.post(URL, json=cuerpo)
        r.raise_for_status()
        return r

    def llamar(self, herramienta: str, **args: Any) -> str:
        r = self._post(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {"name": herramienta, "arguments": args},
            }
        )
        texto = r.content.decode("utf-8", "replace")
        datos = next(line[6:] for line in texto.splitlines() if line.startswith("data: "))
        res = json.loads(datos)["result"]
        if res.get("isError"):
            raise RuntimeError(f"{herramienta}: {res}")
        return "".join(c.get("text", "") for c in res["content"])


def limpio(s: str) -> str:
    return s.encode("utf-8", "replace").decode("utf-8").replace("�", "?").strip()


# --------------------------------------------------------------------------- modelo en memoria
@dataclass
class Nodo:
    id: str
    nombre: str
    clases: list[str]
    nivel: int
    props: dict[str, Any] = field(default_factory=dict)
    hijos: list[Nodo] = field(default_factory=list)

    def p(self, nombre: str) -> str:
        v = self.props.get(nombre)
        return limpio(v) if isinstance(v, str) else ""


LINEA_ARBOL = re.compile(
    r"^(?P<sangria>\s*)- (?P<nombre>.*?) \(`(?P<id>[^`]+)`\) \[(?P<clases>[^\]]*)\]"
)


def arbol(overview: str, raiz_id: str) -> Nodo:
    """Reconstruye el árbol del documento a partir de la sangría de get_project_overview."""
    pila: list[Nodo] = []
    raiz: Nodo | None = None
    for linea in overview.replace("\r", "").split("\n"):
        m = LINEA_ARBOL.match(linea)
        if not m:
            continue
        nivel = len(m["sangria"]) // 2
        nodo = Nodo(
            m["id"], limpio(m["nombre"]), [c.strip() for c in m["clases"].split(",")], nivel
        )
        if nivel == 0:
            if raiz is not None:
                break
            if nodo.id != raiz_id:
                continue
            raiz = nodo
            pila = [nodo]
            continue
        if raiz is None:
            continue
        while pila and pila[-1].nivel >= nivel:
            pila.pop()
        pila[-1].hijos.append(nodo)
        pila.append(nodo)
    if raiz is None:
        raise SystemExit(f"No se encontró el documento {raiz_id} en PROTEUS")
    return raiz


def propiedades(documento: str) -> dict[str, dict[str, Any]]:
    res: dict[str, dict[str, Any]] = {}
    for m in re.finditer(r"```json\n(.*?)\n```", documento, re.S):
        o = json.loads(m.group(1))
        res[o["id"]] = {p["name"]: p.get("value") for p in o.get("properties", [])}
    return res


def completar(n: Nodo, props: dict[str, dict[str, Any]]) -> None:
    n.props = props.get(n.id, {})
    for h in n.hijos:
        completar(h, props)


def buscar(n: Nodo, nombre_seccion: str) -> Nodo:
    if n.nombre == nombre_seccion:
        return n
    for h in n.hijos:
        try:
            return buscar(h, nombre_seccion)
        except KeyError:
            pass
    raise KeyError(nombre_seccion)


# --------------------------------------------------------------------------- render
def bloque(texto: str, sangria: str = "") -> str:
    return "\n".join(sangria + linea if linea else "" for linea in texto.splitlines())


def render_cu(cu: Nodo, actores: dict[str, str]) -> list[str]:
    codigo = cu.p(":Proteus-code")
    out = [f"### {codigo} · {cu.nombre}", ""]
    if cu.p("description"):
        out += [cu.p("description"), ""]
    if cu.p("precondition"):
        out += [f"**Precondición:** {cu.p('precondition')}", ""]
    out.append("**Secuencia normal:**")
    out.append("")
    for i, paso in enumerate(cu.hijos, 1):
        out.append(f"{i}. {texto_accion(paso, actores)}")
        for exc in paso.hijos:
            fin = "continúa el caso de uso" if exc.p("termination") == "resumes" else "termina"
            cond = exc.p("condition") or exc.nombre
            out.append(f"   - *Excepción «{exc.nombre}»*: si {cond}:")
            for acc in exc.hijos:
                out.append(f"     - {texto_accion(acc, actores)}")
            out.append(f"     - …y {fin}.")
    out.append("")
    if cu.p("postcondition"):
        out += [f"**Postcondición:** {cu.p('postcondition')}", ""]
    prio = [cu.p("importance"), cu.p("urgency")]
    if any(x and x != "tbd" for x in prio):
        out += [f"*Importancia: {prio[0]} · Urgencia: {prio[1]}*", ""]
    if cu.p("comments"):
        out += [f"> Comentario del equipo: {cu.p('comments')}", ""]
    return out


def texto_accion(n: Nodo, actores: dict[str, str]) -> str:
    desc = n.p("description") or n.nombre
    if "actor-action" in n.clases:
        ids = n.props.get("actor") or []
        quien = ", ".join(actores.get(i, "Actor") for i in ids) or "El actor"
        return f"**{quien}** {desc}"
    return f"**El sistema** {desc}"


def render_requisito(n: Nodo) -> list[str]:
    codigo = n.p(":Proteus-code")
    fuera = " *(fuera del MVP)*" if codigo in REQ_FUERA else ""
    out = [f"- **{codigo} · {n.nombre}**{fuera}: {bloque(n.p('description'))}"]
    if n.p("comments"):
        out.append(f"  - *Comentario:* {n.p('comments')}")
    return out


def requisitos_md(ers: Nodo) -> str:
    actores = {}
    for a in buscar(ers, "Especificación de actores del sistema").hijos:
        actores[a.id] = a.nombre
    out = [
        "# Requisitos del MVP (instantánea de PROTEUS)",
        "",
        f"> Generado por `scripts/exportar_proteus.py` el {date.today():%d/%m/%Y} desde el ERS de",
        "> MADEJA IR. **No editar a mano**: cambiar en PROTEUS y volver a exportar.",
        "> Los IDs (CU-xxx, REGN-xxx…) son los de PROTEUS; citarlos en tests y commits.",
        "",
        "## Equivalencia de códigos",
        "",
        "Los textos (sobre todo el Documento de Análisis y las dependencias de los CU) citan las",
        "reglas con una numeración antigua **RN-xx** y los requisitos como **RF-xx**. En código,",
        "tests y commits se usan **siempre los códigos de PROTEUS** (REGN-0xx, RQF-0xx).",
        "",
        "| Antiguo | PROTEUS | | Antiguo | PROTEUS |",
        "|---|---|---|---|---|",
        "| RN-01 | REGN-001 Fecha límite de uso | | RN-11 | REGN-010 Existencias en unidades |",
        "| RN-02 | REGN-002 Caducidad por envase | | RN-12 | REGN-011 Trazabilidad por lote |",
        "| RN-03 | REGN-003 Registro de control | | RN-13 | REGN-012 Compra sugerida |",
        "| RN-04 | REGN-004 Estado de los envases | | RN-14 | REGN-013 Envase abierto |",
        "| RN-05 | REGN-005 Prohibición de uso | | RN-15 | REGN-014 Stock mínimo por grupo |",
        "| RN-07 | REGN-006 Producto preferido | | RN-16 | REGN-015 Registro de pedidos |",
        "| RN-08 | REGN-007 Pedido mínimo | | RN-17 | REGN-016 Coherencia lote-línea |",
        "| RN-09 | REGN-008 Sugerencia no vinculante | | RN-18 | REGN-017 Agrupación de pedidos |",
        "| RN-10 | REGN-009 Registro por QR | | RF-nn | RQF-0nn |",
        "",
        "(Deducida comparando los textos; RN-06 no aparece. Algunas citas internas de los propios",
        "REGN usan otra numeración: ante la duda, manda el contenido de la regla.)",
        "",
        "## Alcance",
        "",
        "Fuera del MVP (ver `docs/decisiones/ADR-004-alcance.md`): "
        + ", ".join(sorted(CU_FUERA | REQ_FUERA))
        + ".",
        "",
    ]

    secciones = [
        ("Objetivos de negocio", "Objetivos de negocio", render_requisito),
        ("Actores del sistema", "Especificación de actores del sistema", None),
    ]
    for titulo, seccion, fn in secciones:
        out += [f"## {titulo}", ""]
        for n in buscar(ers, seccion).hijos:
            out += (
                fn(n)
                if fn
                else [f"- **{n.p(':Proteus-code')} · {n.nombre}**: {n.p('description')}"]
            )
        out.append("")

    out += ["## Casos de uso", ""]
    for cu in buscar(ers, "Especificación de casos de uso del sistema").hijos:
        if cu.p(":Proteus-code") in CU_FUERA:
            out += [f"### {cu.p(':Proteus-code')} · {cu.nombre} *(fuera del MVP)*", ""]
            continue
        out += render_cu(cu, actores)

    for titulo, seccion in [
        ("Reglas de negocio", "Requisitos de reglas de negocio del sistema"),
        ("Requisitos funcionales", "Requisitos funcionales del sistema"),
        ("Requisitos no funcionales", "Requisitos no funcionales del sistema"),
        ("Restricciones técnicas", "Restricciones técnicas del sistema"),
        ("Requisitos de integración", "Requisitos de integración del sistema"),
    ]:
        out += [f"## {titulo}", ""]
        out += recorrer_requisitos(buscar(ers, seccion))
        out.append("")

    out += ["## Glosario del dominio", ""]
    for g in buscar(ers, "Glosario de términos del dominio del problema").hijos:
        out.append(f"- **{g.nombre}**: {bloque(g.p('description'))}")
    out.append("")
    return "\n".join(out)


def recorrer_requisitos(n: Nodo) -> list[str]:
    out: list[str] = []
    for h in n.hijos:
        if h.p(":Proteus-code"):
            out += render_requisito(h)
        elif "section" in h.clases:
            out += recorrer_requisitos(h)
    return out


def analisis_md(doc: Nodo) -> str:
    out = [
        "# Documento de Análisis (instantánea de PROTEUS)",
        "",
        f"> Generado por `scripts/exportar_proteus.py` el {date.today():%d/%m/%Y}.",
        "> **No editar a mano.** Las figuras (diagramas y esquemas) están en PROTEUS;",
        "> el diseño final, en Figma (ver `docs/ui.md`).",
        "",
    ]

    def visitar(n: Nodo, nivel: int) -> None:
        if n.nombre in {"Participantes en el proyecto", "Glosario de acrónimos y abreviaturas"}:
            return
        if "section" in n.clases:
            out.extend([f"{'#' * min(nivel, 6)} {n.nombre}", ""])
            for h in n.hijos:
                visitar(h, nivel + 1)
        elif "figure" in n.clases:
            out.extend([f"*[Figura en PROTEUS: {n.nombre} — `{n.p('file')}`]*", ""])
        elif n.p("text"):
            out.extend([n.p("text"), ""])

    for h in doc.hijos:
        visitar(h, 2)
    return "\n".join(out)


def main() -> int:
    try:
        px = Proteus()
    except httpx.HTTPError:
        print("ERROR: PROTEUS no responde en 127.0.0.1:8731. Abre PROTEUS y vuelve a intentarlo.")
        return 1
    overview = px.llamar("get_project_overview")
    for doc_id, destino, fn in [
        (DOC_ERS, "docs/requisitos.md", requisitos_md),
        (DOC_ANALISIS, "docs/analisis.md", analisis_md),
    ]:
        raiz = arbol(overview, doc_id)
        completar(raiz, propiedades(px.llamar("get_document", document_id=doc_id)))
        (RAIZ / destino).write_text(fn(raiz), encoding="utf-8")
        print(f"OK  {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
