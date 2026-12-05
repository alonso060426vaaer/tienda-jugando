"""Esquemas de variante (talla + color + SKU + stock + precio)."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.models.enums import Talla
from app.schemas.common import EsquemaBase


class VarianteBase(BaseModel):
    talla: Talla
    color: str = Field(min_length=2, max_length=40)
    # Regla dura: el precio siempre es mayor que cero.
    precio: Decimal = Field(gt=Decimal("0"), max_digits=10, decimal_places=2)
    stock_minimo: int = Field(default=5, ge=0, le=10000)
    activo: bool = True

    @field_validator("color")
    @classmethod
    def _normalizar_color(cls, valor: str) -> str:
        return " ".join(valor.split()).title()


class VarianteCrear(VarianteBase):
    """Alta de variante. El SKU se genera solo si no se envia."""

    producto_id: int = Field(gt=0)
    stock_inicial: int = Field(default=0, ge=0, le=1000000)
    sku: str | None = Field(default=None, min_length=3, max_length=40)

    @field_validator("sku")
    @classmethod
    def _normalizar_sku(cls, valor: str | None) -> str | None:
        return valor.strip().upper() if valor else None


class VarianteActualizar(BaseModel):
    """El stock NUNCA se edita aqui: solo por movimientos de inventario."""

    talla: Talla | None = None
    color: str | None = Field(default=None, min_length=2, max_length=40)
    precio: Decimal | None = Field(default=None, gt=Decimal("0"), max_digits=10, decimal_places=2)
    stock_minimo: int | None = Field(default=None, ge=0, le=10000)
    activo: bool | None = None


class VarianteLeer(EsquemaBase):
    id: int
    producto_id: int
    talla: Talla
    color: str
    sku: str
    stock: int
    precio: Decimal
    stock_minimo: int
    activo: bool
    creado_en: datetime
    actualizado_en: datetime


class VarianteResumen(EsquemaBase):
    """Version ligera usada en el catalogo, el carrito y los reportes."""

    id: int
    talla: Talla
    color: str
    sku: str
    stock: int
    precio: Decimal
