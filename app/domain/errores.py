"""Errores de validación compartidos por los subsistemas del dominio."""


class DatosIncorrectos(ValueError):
    """Faltan datos obligatorios o alguno no es válido. `campos` nombra los incorrectos, en el
    orden del formulario (CU-010 y CU-012, «Datos incorrectos»)."""

    def __init__(self, campos: list[str]) -> None:
        super().__init__(", ".join(campos))
        self.campos = campos
