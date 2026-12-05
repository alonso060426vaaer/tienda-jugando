"""Modelo de categoria del catalogo (Polos, Pantalones, Casacas, ...)."""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.producto import Producto


class Categoria(Base, TimestampMixin):
    """Agrupacion de productos. Se desactiva, nunca se borra."""

    __tablename__ = "categorias"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text)
    # Borrado logico: una categoria inactiva no aparece en el catalogo.
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    productos: Mapped[list["Producto"]] = relationship(
        back_populates="categoria",
        cascade="save-update, merge",
    )

    @property
    def total_productos(self) -> int:
        return len([p for p in self.productos if p.activo])
