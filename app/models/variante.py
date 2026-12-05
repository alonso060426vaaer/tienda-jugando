"""Modelo de variante: la unidad real de venta e inventario."""

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import Talla, etiqueta_talla

if TYPE_CHECKING:
    from app.models.movimiento_inventario import MovimientoInventario
    from app.models.producto import Producto


class Variante(Base, TimestampMixin):
    """Combinacion unica de talla y color de un producto.

    Reglas duras aplicadas en la propia base de datos:
      - precio siempre mayor que cero
      - stock nunca negativo
      - SKU unico en todo el sistema
      - no se repite la misma talla + color dentro de un producto
    """

    __tablename__ = "variantes"
    __table_args__ = (
        UniqueConstraint("producto_id", "talla", "color", name="variante_unica"),
        CheckConstraint("precio > 0", name="precio_positivo"),
        CheckConstraint("stock >= 0", name="stock_no_negativo"),
        CheckConstraint("stock_minimo >= 0", name="stock_minimo_no_negativo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    producto_id: Mapped[int] = mapped_column(
        ForeignKey("productos.id", ondelete="CASCADE"), index=True, nullable=False
    )
    talla: Mapped[Talla] = mapped_column(
        Enum(Talla, native_enum=False, length=20), index=True, nullable=False
    )
    color: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    sku: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    stock: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # El precio YA INCLUYE IGV: es lo que paga el cliente en caja.
    precio: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    # Umbral por debajo del cual la variante aparece en el reporte de stock critico.
    stock_minimo: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)

    # --- Relaciones ---
    producto: Mapped["Producto"] = relationship(back_populates="variantes", lazy="joined")
    movimientos: Mapped[list["MovimientoInventario"]] = relationship(
        back_populates="variante",
        cascade="all, delete-orphan",
        order_by="MovimientoInventario.id.desc()",
    )

    # ------------------------------------------------------------------
    # Ayudas de lectura
    # ------------------------------------------------------------------
    @property
    def hay_stock(self) -> bool:
        return self.stock > 0

    @property
    def stock_critico(self) -> bool:
        return self.stock <= self.stock_minimo

    @property
    def talla_legible(self) -> str:
        return etiqueta_talla(self.talla)

    @property
    def descripcion_corta(self) -> str:
        nombre = self.producto.nombre if self.producto else "Producto"
        return f"{nombre} - Talla {self.talla_legible} - {self.color}"

    def tiene_stock_para(self, cantidad: int) -> bool:
        return self.stock >= cantidad
