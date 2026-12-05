"""Bitacora inmutable de movimientos de inventario.

Invariante del sistema: ningun servicio modifica variantes.stock
directamente. Todo cambio pasa por servicio_inventario, que en la misma
transaccion actualiza el stock y escribe aqui su registro. Si no hay
movimiento, no hubo cambio de stock.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import TipoMovimiento, TipoReferencia

if TYPE_CHECKING:
    from app.models.usuario import Usuario
    from app.models.variante import Variante


class MovimientoInventario(Base):
    """Registro historico de una entrada o salida de stock.

    No hereda TimestampMixin porque es un registro que nunca se actualiza:
    solo necesita la fecha de creacion.
    """

    __tablename__ = "movimientos_inventario"
    __table_args__ = (
        CheckConstraint("cantidad <> 0", name="cantidad_movimiento_no_cero"),
        CheckConstraint("stock_anterior >= 0", name="stock_anterior_no_negativo"),
        CheckConstraint("stock_nuevo >= 0", name="stock_nuevo_no_negativo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    variante_id: Mapped[int] = mapped_column(
        ForeignKey("variantes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    tipo: Mapped[TipoMovimiento] = mapped_column(
        Enum(TipoMovimiento, native_enum=False, length=20), index=True, nullable=False
    )
    # Con signo: positivo entra al almacen, negativo sale.
    cantidad: Mapped[int] = mapped_column(Integer, nullable=False)
    stock_anterior: Mapped[int] = mapped_column(Integer, nullable=False)
    stock_nuevo: Mapped[int] = mapped_column(Integer, nullable=False)

    # Referencia polimorfica al documento que provoco el movimiento.
    referencia_tipo: Mapped[TipoReferencia] = mapped_column(
        Enum(TipoReferencia, native_enum=False, length=20),
        default=TipoReferencia.MANUAL,
        nullable=False,
    )
    referencia_id: Mapped[int | None] = mapped_column(Integer, index=True)

    usuario_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"), index=True
    )
    motivo: Mapped[str | None] = mapped_column(Text)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True, nullable=False
    )

    # --- Relaciones ---
    variante: Mapped["Variante"] = relationship(back_populates="movimientos", lazy="joined")
    usuario: Mapped["Usuario | None"] = relationship(back_populates="movimientos")

    @property
    def es_entrada(self) -> bool:
        return self.cantidad > 0

    @property
    def cantidad_absoluta(self) -> int:
        return abs(self.cantidad)
