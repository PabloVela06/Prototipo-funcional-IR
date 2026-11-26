"""Correo de alertas (RINT-001): backend `file` (desarrollo y tests) o `smtp`."""

import smtplib
import uuid
from email.message import EmailMessage
from pathlib import Path
from typing import Protocol

from app import config


class ErrorCorreo(Exception):
    """El correo no ha podido enviarse."""


class EnviadorCorreo(Protocol):
    def enviar(self, destinatario: str, asunto: str, cuerpo: str) -> None: ...


def _mensaje(destinatario: str, asunto: str, cuerpo: str) -> EmailMessage:
    m = EmailMessage()
    m["To"] = destinatario
    m["From"] = "alertas@clinicadelpie.local"
    m["Subject"] = asunto
    m.set_content(cuerpo)
    return m


class EnviadorArchivo:
    """Guarda cada correo como un `.eml` en la carpeta de salida."""

    def __init__(self, carpeta: Path) -> None:
        self.carpeta = carpeta

    def enviar(self, destinatario: str, asunto: str, cuerpo: str) -> None:
        try:
            self.carpeta.mkdir(parents=True, exist_ok=True)
            nombre = f"{uuid.uuid4().hex}.eml"
            (self.carpeta / nombre).write_bytes(bytes(_mensaje(destinatario, asunto, cuerpo)))
        except OSError as e:
            raise ErrorCorreo(str(e)) from e


class EnviadorSmtp:
    def __init__(self, cfg: config.Config) -> None:
        self.cfg = cfg

    def enviar(self, destinatario: str, asunto: str, cuerpo: str) -> None:
        try:
            with smtplib.SMTP(self.cfg.smtp_host, self.cfg.smtp_port, timeout=15) as s:
                if self.cfg.smtp_user:
                    s.starttls()
                    s.login(self.cfg.smtp_user, self.cfg.smtp_password)
                s.send_message(_mensaje(destinatario, asunto, cuerpo))
        except (OSError, smtplib.SMTPException) as e:
            raise ErrorCorreo(str(e)) from e


def crear_enviador(cfg: config.Config) -> EnviadorCorreo:
    if cfg.email_backend == "smtp":
        return EnviadorSmtp(cfg)
    return EnviadorArchivo(cfg.outbox_dir)
