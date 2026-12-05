"""Esquemas del carrito de compra."""

from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.common import EsquemaBase
from app.schemas.variante import VarianteResumen

CANTIDAD_MAXIMA_POR_LINEA = 999


class ItemCarritoAgregar(BaseModel):
    """Agregar una variante al carrito del vendedor."""

    variante_id: int = Field(gt=0)
    cantidad: int = Field(default=1, gt=0, le=CANTIDAD_MAXIMA_POR_LINEA)


class ItemCarritoActualizar(BaseModel):
    """Fijar la cantidad exacta de una linea ya existente."""

    cantidad: int = Field(gt=0, le=CANTIDAD_MAXIMA_POR_LINEA)


class ItemCarritoLeer(EsquemaBase):
    id: int
    variante_id: int
    cantidad: int
    precio_unitario: Decimal
    variante: VarianteResumen


class CarritoLeer(EsquemaBase):
    id: int
    usuario_id: int
    cliente_id: int | None
    items: list[ItemCarritoLeer] = Field(default_factory=list)
    cantidad_articulos: int = 0
    total_bruto: Decimal = Decimal("0.00")


class ResumenCarrito(BaseModel):
    """Totales provisionales que se muestran antes de confirmar la venta."""

    cantidad_articulos: int
    total_bruto: Decimal
    descuento_total: Decimal
    base_imponible: Decimal
    igv: Decimal
    total: Decimal
    tasa_igv: Decimal
