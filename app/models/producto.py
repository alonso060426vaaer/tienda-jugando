"""Modelo de producto. Lo que se vende realmente son sus variantes."""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import Genero

if TYPE_CHECKING:
    from app.models.categoria import Categoria
    from app.models.variante import Variante


class Producto(Base, TimestampMixin):
    """Modelo de prenda. El stock y el precio viven en cada variante."""

    __tablename__ = "productos"
    __table_args__ = (
        Index("ix_productos_busqueda", "nombre", "marca"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    categoria_id: Mapped[int] = mapped_column(
        ForeignKey("categorias.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    nombre: Mapped[str] = mapped_column(String(140), nullable=False)
    slug: Mapped[str] = mapped_column(String(180), unique=True, index=True, nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text)
    marca: Mapped[str | None] = mapped_column(String(80), index=True)
    genero: Mapped[Genero] = mapped_column(
        Enum(Genero, native_enum=False, length=20),
        default=Genero.UNISEX,
        nullable=False,
    )
    # Ruta relativa dentro de app/static/, por ejemplo "uploads/productos/polo-ab12cd34.jpg"
    imagen: Mapped[str | None] = mapped_column(String(255))
    # Borrado logico: un producto con ventas jamas se elimina fisicamente.
    activo: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)

    # --- Relaciones ---
    categoria: Mapped["Categoria"] = relationship(back_populates="productos", lazy="joined")
    variantes: Mapped[list["Variante"]] = relationship(
        back_populates="producto",
        cascade="all, delete-orphan",
        order_by="Variante.talla",
    )

    # ------------------------------------------------------------------
    # Datos derivados que el catalogo necesita mostrar
    # ------------------------------------------------------------------
    @property
    def variantes_activas(self) -> list["Variante"]:
        return [v for v in self.variantes if v.activo]

    @property
    def stock_total(self) -> int:
        return sum(v.stock for v in self.variantes_activas)

    @property
    def precio_minimo(self):
        precios = [v.precio for v in self.variantes_activas]
        return min(precios) if precios else None

    @property
    def precio_maximo(self):
        precios = [v.precio for v in self.variantes_activas]
        return max(precios) if precios else None

    @property
    def tallas_disponibles(self) -> list:
        """Tallas con stock, sin repetir, en el orden en que fueron cargadas."""
        vistas: list = []
        for variante in self.variantes_activas:
            if variante.stock > 0 and variante.talla not in vistas:
                vistas.append(variante.talla)
        return vistas

    @property
    def colores_disponibles(self) -> list[str]:
        vistos: list[str] = []
        for variante in self.variantes_activas:
            if variante.stock > 0 and variante.color not in vistos:
                vistos.append(variante.color)
        return vistos
