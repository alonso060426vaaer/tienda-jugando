"""Modelo de cliente. Una venta puede no tener cliente (publico general)."""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import TipoDocumento

if TYPE_CHECKING:
    from app.models.venta import Venta


class Cliente(Base, TimestampMixin):
    """Persona o empresa que compra."""

    __tablename__ = "clientes"

    id: Mapped[int] = mapped_column(primary_key=True)
    tipo_documento: Mapped[TipoDocumento] = mapped_column(
        Enum(TipoDocumento, native_enum=False, length=20),
        default=TipoDocumento.DNI,
        nullable=False,
    )
    # Puede ser nulo para clientes ocasionales; si existe, es unico.
    numero_documento: Mapped[str | None] = mapped_column(String(20), unique=True, index=True)
    nombre_completo: Mapped[str] = mapped_column(String(140), index=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(120))
    telefono: Mapped[str | None] = mapped_column(String(20))
    direccion: Mapped[str | None] = mapped_column(Text)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    ventas: Mapped[list["Venta"]] = relationship(back_populates="cliente")

    @property
    def documento_legible(self) -> str:
        if not self.numero_documento:
            return "Sin documento"
        return f"{self.tipo_documento.value} {self.numero_documento}"
