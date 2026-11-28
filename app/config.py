"""Configuración leída de variables de entorno (.env). Ver .env.example."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent

load_dotenv(RAIZ / ".env")


@dataclass(frozen=True)
class Clinica:
    nombre: str
    subtitulo: str


@dataclass(frozen=True)
class Usuario:
    nombre: str
    rol: str

    @property
    def iniciales(self) -> str:
        return "".join(p[0] for p in self.nombre.split()[:2]).upper()


# Usuario único (ACT-001) y marca de la clínica. Constantes hasta que perfil-01 los haga editables.
CLINICA = Clinica("Clínica del pie", "Control de caducidades")
USUARIO = Usuario("Rafael Velázquez", "Podólogo")


@dataclass(frozen=True)
class Config:
    database_url: str
    email_backend: str  # "file" (desarrollo: .eml en var/outbox) o "smtp"
    outbox_dir: Path
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_password: str
    alertas_hora: int  # hora del día de la revisión diaria (actor Tiempo, ACT-002)
    fecha_fija: str | None  # AAAA-MM-DD: fija el "hoy" del reloj (pruebas y demos)
    planificador: bool = True  # arranca la revisión diaria automática con la app
    # Al arrancar, borra la base y la vuelve a llenar con los datos de demostración (app/db/seed.py)
    datos_demo: bool = False


def _url_bd(url: str) -> str:
    """Las rutas SQLite relativas se resuelven desde la raíz del repo, no desde el cwd."""
    prefijo = "sqlite:///"
    if url.startswith(prefijo) and url != prefijo + ":memory:":
        ruta = Path(url[len(prefijo) :])
        if not ruta.is_absolute():
            ruta = RAIZ / ruta
        ruta.parent.mkdir(parents=True, exist_ok=True)
        return prefijo + ruta.as_posix()
    return url


def _ruta(valor: str) -> Path:
    p = Path(valor)
    return p if p.is_absolute() else RAIZ / p


def cargar() -> Config:
    return Config(
        database_url=_url_bd(os.getenv("DATABASE_URL", "sqlite:///var/madeja.db")),
        email_backend=os.getenv("EMAIL_BACKEND", "file"),
        outbox_dir=_ruta(os.getenv("OUTBOX_DIR", "var/outbox")),
        smtp_host=os.getenv("SMTP_HOST", "localhost"),
        smtp_port=int(os.getenv("SMTP_PORT", "25")),
        smtp_user=os.getenv("SMTP_USER", ""),
        smtp_password=os.getenv("SMTP_PASSWORD", ""),
        alertas_hora=int(os.getenv("ALERTAS_HORA", "8")),
        fecha_fija=os.getenv("FECHA_FIJA") or None,
        planificador=os.getenv("PLANIFICADOR", "1") != "0",
        datos_demo=os.getenv("DATOS_DEMO_AL_ARRANCAR", "1") != "0",
    )
