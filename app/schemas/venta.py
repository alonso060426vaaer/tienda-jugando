"""Esquemas de venta y comprobante."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

from app.models.enums import EstadoVenta, MetodoPago
from app.schemas.cliente import ClienteResumen
from app.schemas.common import EsquemaBase


class VentaConfirmar(BaseModel):
    """Datos que el vendedor completa al cerrar el carrito."""

    cliente_id: int | None = Field(default=None, gt=0)
    metodo_pago: MetodoPago = MetodoPago.EFECTIVO
    # Descuento global en importe, no en porcentaje.
    descuento_total: Decimal = Field(
        default=Decimal("0.00"), ge=Decimal("0"), max_digits=12, decimal_places=2
    )
    observaciones: str | None = Field(default=None, max_length=1000)


class DetalleVentaLeer(EsquemaBase):
    id: int
    variante_id: int
    cantidad: int
    precio_unitario: Decimal
    descuento: Decimal
    total_linea: Decimal
    cantidad_devuelta: int
    sku_snapshot: str
    nombre_producto_snapshot: str
    talla_snapshot: str
    color_snapshot: str


class VentaLeer(EsquemaBase):
    id: int
    codigo: str
    cliente_id: int | None
    usuario_id: int
    fecha: datetime
    total_bruto: Decimal
    descuento_total: Decimal
    base_imponible: Decimal
    igv: Decimal
    tasa_igv: Decimal
    total: Decimal
    metodo_pago: MetodoPago
    estado: EstadoVenta
    observaciones: str | None


class VentaDetalle(VentaLeer):
    """Comprobante completo: cabecera, cliente y lineas."""

    cliente: ClienteResumen | None = None
    detalles: list[DetalleVentaLeer] = Field(default_factory=list)


class VentaResumen(EsquemaBase):
    """Fila del listado de ventas."""

    id: int
    codigo: str
    fecha: datetime
    total: Decimal
    estado: EstadoVenta
    metodo_pago: MetodoPago
    nombre_cliente: str = "Publico general"
    cantidad_articulos: int = 0


class FiltrosVenta(BaseModel):
    """Criterios para el historico de ventas."""

    busqueda: str | None = Field(default=None, max_length=60)
    cliente_id: int | None = Field(default=None, gt=0)
    usuario_id: int | None = Field(default=None, gt=0)
    estado: EstadoVenta | None = None
    metodo_pago: MetodoPago | None = None
    desde: date | None = None
    hasta: date | None = None
    pagina: int = Field(default=1, ge=1)
    tamano: int = Field(default=20, ge=1, le=100)

    @model_validator(mode="after")
    def _validar_rango_fechas(self) -> "FiltrosVenta":
        if self.desde and self.hasta and self.desde > self.hasta:
            raise ValueError("La fecha inicial no puede ser posterior a la final")
        return self

    @property
    def offset(self) -> int:
        return (self.pagina - 1) * self.tamano


class AnulacionVenta(BaseModel):
    """Anulacion completa de una venta: repone todo el stock."""

    motivo: str = Field(min_length=5, max_length=500)
