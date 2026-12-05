"""Modelos de venta y de sus lineas de detalle."""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import EstadoVenta, MetodoPago

if TYPE_CHECKING:
    from app.models.cliente import Cliente
    from app.models.devolucion import Devolucion
    from app.models.usuario import Usuario
    from app.models.variante import Variante


class Venta(Base, TimestampMixin):
    """Cabecera del comprobante.

    Los importes se congelan al confirmar la venta: aunque despues cambien
    los precios o la tasa de IGV, el comprobante emitido no se altera.
    """

    __tablename__ = "ventas"
    __table_args__ = (
        CheckConstraint("total >= 0", name="total_no_negativo"),
        CheckConstraint("descuento_total >= 0", name="descuento_no_negativo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)

    cliente_id: Mapped[int | None] = mapped_column(
        ForeignKey("clientes.id", ondelete="SET NULL"), index=True
    )
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"), index=True, nullable=False
    )

    fecha: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True, nullable=False
    )

    # --- Importes (el precio de las variantes ya incluye IGV) ---
    total_bruto: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    descuento_total: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    base_imponible: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    igv: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    # Tasa congelada al momento de emitir, para que el desglose sea reproducible.
    tasa_igv: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    metodo_pago: Mapped[MetodoPago] = mapped_column(
        Enum(MetodoPago, native_enum=False, length=20),
        default=MetodoPago.EFECTIVO,
        nullable=False,
    )
    estado: Mapped[EstadoVenta] = mapped_column(
        Enum(EstadoVenta, native_enum=False, length=25),
        default=EstadoVenta.COMPLETADA,
        index=True,
        nullable=False,
    )
    observaciones: Mapped[str | None] = mapped_column(Text)

    # --- Relaciones ---
    cliente: Mapped["Cliente | None"] = relationship(back_populates="ventas", lazy="joined")
    usuario: Mapped["Usuario"] = relationship(back_populates="ventas", lazy="joined")
    detalles: Mapped[list["DetalleVenta"]] = relationship(
        back_populates="venta",
        cascade="all, delete-orphan",
        order_by="DetalleVenta.id",
    )
    devoluciones: Mapped[list["Devolucion"]] = relationship(
        back_populates="venta",
        cascade="all, delete-orphan",
        order_by="Devolucion.id",
    )

    # ------------------------------------------------------------------
    # Ayudas de lectura
    # ------------------------------------------------------------------
    @property
    def cantidad_articulos(self) -> int:
        return sum(detalle.cantidad for detalle in self.detalles)

    @property
    def nombre_cliente(self) -> str:
        return self.cliente.nombre_completo if self.cliente else "Publico general"

    @property
    def tiene_devoluciones(self) -> bool:
        return any(detalle.cantidad_devuelta > 0 for detalle in self.detalles)

    @property
    def es_anulable(self) -> bool:
        """Solo se anula una venta completa que aun no tiene devoluciones."""
        return self.estado == EstadoVenta.COMPLETADA and not self.tiene_devoluciones

    @property
    def admite_devolucion(self) -> bool:
        return self.estado in {EstadoVenta.COMPLETADA, EstadoVenta.DEVUELTA_PARCIAL}


class DetalleVenta(Base, TimestampMixin):
    """Linea del comprobante.

    Guarda una copia (snapshot) de los datos del producto: si manana se
    renombra la prenda o cambia su SKU, el comprobante sigue siendo fiel
    a lo que se vendio ese dia.
    """

    __tablename__ = "detalles_venta"
    __table_args__ = (
        CheckConstraint("cantidad > 0", name="cantidad_positiva"),
        CheckConstraint("precio_unitario > 0", name="precio_unitario_positivo"),
        CheckConstraint("cantidad_devuelta >= 0", name="devuelta_no_negativa"),
        CheckConstraint("cantidad_devuelta <= cantidad", name="devuelta_no_excede"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    venta_id: Mapped[int] = mapped_column(
        ForeignKey("ventas.id", ondelete="CASCADE"), index=True, nullable=False
    )
    variante_id: Mapped[int] = mapped_column(
        ForeignKey("variantes.id", ondelete="RESTRICT"), index=True, nullable=False
    )

    cantidad: Mapped[int] = mapped_column(Integer, nullable=False)
    precio_unitario: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    descuento: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    total_linea: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    cantidad_devuelta: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # --- Snapshot historico ---
    sku_snapshot: Mapped[str] = mapped_column(String(40), nullable=False)
    nombre_producto_snapshot: Mapped[str] = mapped_column(String(140), nullable=False)
    talla_snapshot: Mapped[str] = mapped_column(String(20), nullable=False)
    color_snapshot: Mapped[str] = mapped_column(String(40), nullable=False)

    # --- Relaciones ---
    venta: Mapped["Venta"] = relationship(back_populates="detalles")
    variante: Mapped["Variante"] = relationship(lazy="joined")

    @property
    def cantidad_devolvible(self) -> int:
        """Unidades que aun pueden devolverse en esta linea."""
        return self.cantidad - self.cantidad_devuelta

    @property
    def totalmente_devuelto(self) -> bool:
        return self.cantidad_devuelta >= self.cantidad

    @property
    def precio_unitario_neto(self) -> Decimal:
        """Precio efectivo por unidad tras aplicar el descuento de la linea."""
        if self.cantidad == 0:
            return Decimal("0.00")
        return self.total_linea / Decimal(self.cantidad)

    @property
    def descripcion(self) -> str:
        talla = self.talla_snapshot.replace("T_", "")
        return f"{self.nombre_producto_snapshot} / {talla} / {self.color_snapshot}"
