"""Modelos de devolucion: cabecera y lineas devueltas."""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.usuario import Usuario
    from app.models.variante import Variante
    from app.models.venta import DetalleVenta, Venta


class Devolucion(Base, TimestampMixin):
    """Acto de devolucion sobre una venta concreta.

    Existe como documento propio para poder auditar quien devolvio que,
    cuando y por que motivo, como un solo evento.
    """

    __tablename__ = "devoluciones"
    __table_args__ = (
        CheckConstraint("total_devuelto >= 0", name="total_devuelto_no_negativo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    venta_id: Mapped[int] = mapped_column(
        ForeignKey("ventas.id", ondelete="CASCADE"), index=True, nullable=False
    )
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    fecha: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True, nullable=False
    )
    motivo: Mapped[str | None] = mapped_column(Text)
    total_devuelto: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    # --- Relaciones ---
    venta: Mapped["Venta"] = relationship(back_populates="devoluciones", lazy="joined")
    usuario: Mapped["Usuario"] = relationship(back_populates="devoluciones", lazy="joined")
    detalles: Mapped[list["DetalleDevolucion"]] = relationship(
        back_populates="devolucion",
        cascade="all, delete-orphan",
        order_by="DetalleDevolucion.id",
    )

    @property
    def cantidad_articulos(self) -> int:
        return sum(detalle.cantidad for detalle in self.detalles)


class DetalleDevolucion(Base, TimestampMixin):
    """Linea devuelta: apunta a la linea original de la venta."""

    __tablename__ = "detalles_devolucion"
    __table_args__ = (
        CheckConstraint("cantidad > 0", name="cantidad_devolucion_positiva"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    devolucion_id: Mapped[int] = mapped_column(
        ForeignKey("devoluciones.id", ondelete="CASCADE"), index=True, nullable=False
    )
    detalle_venta_id: Mapped[int] = mapped_column(
        ForeignKey("detalles_venta.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    variante_id: Mapped[int] = mapped_column(
        ForeignKey("variantes.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    cantidad: Mapped[int] = mapped_column(Integer, nullable=False)
    precio_unitario: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    total_linea: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    # --- Relaciones ---
    devolucion: Mapped["Devolucion"] = relationship(back_populates="detalles")
    detalle_venta: Mapped["DetalleVenta"] = relationship(lazy="joined")
    variante: Mapped["Variante"] = relationship(lazy="joined")
