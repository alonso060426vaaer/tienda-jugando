"""Carrito de compra persistido en base de datos.

Se guarda en BD y no en la cookie para que el vendedor no pierda una venta
a medias si cierra el navegador o cambia de equipo.

Importante: agregar al carrito NO reserva stock. La validacion y el
descuento ocurren recien al confirmar la venta, dentro de la transaccion.
"""

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import EstadoCarrito

if TYPE_CHECKING:
    from app.models.cliente import Cliente
    from app.models.usuario import Usuario
    from app.models.variante import Variante


class Carrito(Base, TimestampMixin):
    """Borrador de venta perteneciente a un vendedor."""

    __tablename__ = "carritos"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), index=True, nullable=False
    )
    cliente_id: Mapped[int | None] = mapped_column(
        ForeignKey("clientes.id", ondelete="SET NULL"), index=True
    )
    estado: Mapped[EstadoCarrito] = mapped_column(
        Enum(EstadoCarrito, native_enum=False, length=20),
        default=EstadoCarrito.ABIERTO,
        index=True,
        nullable=False,
    )

    # --- Relaciones ---
    usuario: Mapped["Usuario"] = relationship(back_populates="carritos")
    cliente: Mapped["Cliente | None"] = relationship(lazy="joined")
    items: Mapped[list["ItemCarrito"]] = relationship(
        back_populates="carrito",
        cascade="all, delete-orphan",
        order_by="ItemCarrito.id",
    )

    # ------------------------------------------------------------------
    # Totales provisionales (el calculo definitivo lo hace servicio_venta)
    # ------------------------------------------------------------------
    @property
    def esta_vacio(self) -> bool:
        return len(self.items) == 0

    @property
    def cantidad_articulos(self) -> int:
        return sum(item.cantidad for item in self.items)

    @property
    def total_bruto(self) -> Decimal:
        return sum((item.total_linea for item in self.items), Decimal("0.00"))


class ItemCarrito(Base, TimestampMixin):
    """Linea del carrito. Congela el precio vigente al momento de agregar."""

    __tablename__ = "items_carrito"
    __table_args__ = (
        # Agregar dos veces la misma variante suma cantidad, no duplica la linea.
        UniqueConstraint("carrito_id", "variante_id", name="item_carrito_unico"),
        CheckConstraint("cantidad > 0", name="cantidad_item_positiva"),
        CheckConstraint("precio_unitario > 0", name="precio_item_positivo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    carrito_id: Mapped[int] = mapped_column(
        ForeignKey("carritos.id", ondelete="CASCADE"), index=True, nullable=False
    )
    variante_id: Mapped[int] = mapped_column(
        ForeignKey("variantes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    cantidad: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    precio_unitario: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    # --- Relaciones ---
    carrito: Mapped["Carrito"] = relationship(back_populates="items")
    variante: Mapped["Variante"] = relationship(lazy="joined")

    @property
    def total_linea(self) -> Decimal:
        return self.precio_unitario * Decimal(self.cantidad)

    @property
    def stock_suficiente(self) -> bool:
        """Aviso temprano en la vista; la validacion real es al confirmar."""
        return self.variante is not None and self.variante.stock >= self.cantidad
