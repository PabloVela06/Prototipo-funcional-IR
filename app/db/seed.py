"""Datos de demostración (`make seed`).

Reinicia la base de datos (borra todas las tablas y las crea de nuevo) y carga lo justo para
simular una compra sugerida: los productos que venden los proveedores ficticios del catálogo de
prueba (ADR-006, `app/integrations/catalogo_prueba.json`) con las mismas claves, y existencias que
hacen que haya algo que reponer. Con `DATOS_DEMO_AL_ARRANCAR` activo (por defecto), la app hace este
mismo reinicio cada vez que arranca, para poder simular siempre la compra sugerida. Los precios,
pedidos mínimos y gastos de envío NO se guardan: salen del catálogo (REST-003). No crea pedidos
(REGN-008).

    uv run python scripts/tasks.py seed
"""

import sys
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app import clock, config
from app.clock import Reloj
from app.db.base import Base, crear_engine, crear_sesiones
from app.db.models import Envase, GrupoFuncional, Lote, Marca, Producto, Proveedor
from app.domain.grupos import clave_nombre

PROVEEDORES = (
    # (nombre, url). Las claves coinciden con las del catálogo de prueba. Sanitrade figura como
    # «página no disponible» en el catálogo: sirve para ver el aviso de proveedor caído (CU-009).
    ("Fresco podología", "https://www.frescopodologia.example"),
    ("Podomed", "https://www.podomed.example"),
    ("Sanitrade", "https://www.sanitrade.example"),
)


@dataclass(frozen=True)
class _Demo:
    grupo: str
    producto: str  # su clave debe estar en el catálogo de prueba
    marca: str
    unidades_por_envase: int
    validez_meses: int | None
    stock_minimo: int  # unidades (REGN-014)
    # Lotes en stock: (número, días hasta la caducidad, envases)
    lotes: tuple[tuple[str, int, int], ...]


DEMO = (
    # Stock bajo: 4 uds frente a un mínimo de 10.
    _Demo("Antisépticos", "Povidona yodada 125 ml", "Dermaclin", 1, 6, 10, (("PV-2411", 300, 4),)),
    # Stock bajo: 200 uds frente a un mínimo de 500.
    _Demo(
        "Material de curas",
        "Gasa estéril 10x10",
        "Sterilgas",
        100,
        None,
        500,
        (("GS-0987", 400, 2),),
    ),
    # Stock suficiente (400 ≥ 300), pero un envase caduca en 20 días: entra por REGN-012.
    _Demo(
        "Bisturíes",
        "Hoja de bisturí nº 15",
        "Surgiblade",
        100,
        None,
        300,
        (("BS-1502", 20, 1), ("BS-1501", 400, 3)),
    ),
)


def sembrar(sesion: Session, reloj: Reloj) -> None:
    """Crea los datos de demostración en una base vacía."""
    hoy = reloj.hoy()
    proveedores = {
        nombre: Proveedor(nombre=nombre, clave=clave_nombre(nombre), url=url)
        for nombre, url in PROVEEDORES
    }
    sesion.add_all(proveedores.values())
    for demo in DEMO:
        grupo = GrupoFuncional(
            nombre=demo.grupo, clave=clave_nombre(demo.grupo), stock_minimo=demo.stock_minimo
        )
        marca = Marca(nombre=demo.marca, clave=clave_nombre(demo.marca))
        producto = Producto(
            nombre=demo.producto,
            clave=clave_nombre(demo.producto),
            marca=marca,
            grupo=grupo,
            unidades_por_envase=demo.unidades_por_envase,
            validez_meses=demo.validez_meses,
        )
        sesion.add_all([grupo, marca, producto])
        sesion.flush()
        grupo.producto_preferido_id = producto.id
        for numero, dias, envases in demo.lotes:
            sesion.add(
                Lote(
                    numero=numero,
                    caducidad=hoy + timedelta(days=dias),
                    fecha_recepcion=hoy - timedelta(days=15),
                    producto=producto,
                    proveedor=proveedores["Fresco podología"],
                    envases=[Envase() for _ in range(envases)],
                )
            )
    sesion.commit()


def reiniciar(engine: Engine, reloj: Reloj) -> None:
    """Borra todas las tablas, las crea de nuevo y carga los datos de demostración.

    La usan `make seed` y el arranque de la app con `DATOS_DEMO_AL_ARRANCAR` activo.
    """
    with engine.connect() as conexion:
        # Grupo y producto se referencian entre sí (producto preferido): con datos, SQLite no puede
        # borrar las tablas con las claves foráneas activas. Se desactivan solo durante el borrado.
        if engine.dialect.name == "sqlite":
            conexion.exec_driver_sql("PRAGMA foreign_keys=OFF")
        Base.metadata.drop_all(conexion)
        conexion.commit()
        if engine.dialect.name == "sqlite":
            conexion.exec_driver_sql("PRAGMA foreign_keys=ON")
    Base.metadata.create_all(engine)
    with crear_sesiones(engine)() as sesion:
        sembrar(sesion, reloj)


def main() -> int:
    cfg = config.cargar()
    engine = crear_engine(cfg.database_url)
    reiniciar(engine, clock.desde_config(cfg.fecha_fija))
    engine.dispose()
    sys.stdout.buffer.write(
        "Base de datos reiniciada con datos de demostración: 3 proveedores, 3 grupos y 3 productos "
        "del catálogo de prueba.\n".encode()
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
