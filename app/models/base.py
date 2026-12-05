"""Clase base declarativa y mixin de marcas de tiempo."""

from datetime import datetime

from sqlalchemy import DateTime, MetaData, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Convencion de nombres para indices y restricciones.
# Sin esto, Alembic no puede generar migraciones estables en SQLite.
CONVENCION_NOMBRES = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Base declarativa de todos los modelos."""

    metadata = MetaData(naming_convention=CONVENCION_NOMBRES)

    def __repr__(self) -> str:  # pragma: no cover - solo depuracion
        identificador = getattr(self, "id", None)
        return f"<{self.__class__.__name__} id={identificador}>"


class TimestampMixin:
    """Marcas de tiempo obligatorias en todas las tablas del sistema."""

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
