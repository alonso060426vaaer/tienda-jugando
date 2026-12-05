"""Motor de base de datos, fabrica de sesiones y dependencia de FastAPI.

Preparado para SQLite (desarrollo) y PostgreSQL (produccion): basta con
cambiar DATABASE_URL en el .env, sin tocar una linea de codigo.
"""

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import config
from app.models.base import Base


def _crear_engine() -> Engine:
    """Crea el engine con los argumentos propios de cada motor."""
    argumentos: dict = {"echo": config.database_echo, "future": True}

    if config.es_sqlite:
        # SQLite exige desactivar la comprobacion de hilo para usarlo con FastAPI.
        argumentos["connect_args"] = {"check_same_thread": False}
    else:
        # PostgreSQL: pool con verificacion previa para conexiones caidas.
        argumentos["pool_pre_ping"] = True
        argumentos["pool_size"] = 10
        argumentos["max_overflow"] = 20

    return create_engine(config.database_url, **argumentos)


engine = _crear_engine()


@event.listens_for(engine, "connect")
def _configurar_conexion_sqlite(conexion_dbapi, _registro) -> None:
    """SQLite ignora las claves foraneas salvo que se activen por conexion."""
    if not config.es_sqlite:
        return
    cursor = conexion_dbapi.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SesionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    # Los objetos siguen legibles despues del commit (necesario en las plantillas).
    expire_on_commit=False,
    class_=Session,
)


def obtener_db() -> Generator[Session, None, None]:
    """Dependencia de FastAPI: entrega una sesion y garantiza su cierre.

    El control transaccional (commit / rollback) es responsabilidad de los
    servicios, nunca de los endpoints ni de los repositorios.
    """
    db = SesionLocal()
    try:
        yield db
    finally:
        db.close()


def crear_tablas() -> None:
    """Crea el esquema completo. Se usa en el seed y en las pruebas.

    En produccion el esquema se gestiona con Alembic.
    """
    import app.models  # noqa: F401  (registra todos los modelos en Base.metadata)

    Base.metadata.create_all(bind=engine)


def eliminar_tablas() -> None:
    """Borra el esquema completo. Solo para desarrollo y pruebas."""
    import app.models  # noqa: F401

    Base.metadata.drop_all(bind=engine)
