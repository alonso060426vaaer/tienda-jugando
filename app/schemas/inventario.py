"""Esquemas de movimientos de inventario."""

from datetime import date, datetime

from pydantic import BaseModel, Field, model_validator

from app.models.enums import TipoMovimiento, TipoReferencia
from app.schemas.common import EsquemaBase


class IngresoStock(BaseModel):
    """Entrada manual de mercaderia (compra o stock inicial)."""

    variante_id: int = Field(gt=0)
    cantidad: int = Field(gt=0, le=1000000)
    tipo: TipoMovimiento = TipoMovimiento.COMPRA
    motivo: str | None = Field(default=None, max_length=500)


class AjusteStock(BaseModel):
    """Ajuste por inventario fisico: se indica el stock real contado."""

    variante_id: int = Field(gt=0)
    stock_real: int = Field(ge=0, le=1000000)
    motivo: str = Field(min_length=3, max_length=500)


class MovimientoLeer(EsquemaBase):
    id: int
    variante_id: int
    tipo: TipoMovimiento
    cantidad: int
    stock_anterior: int
    stock_nuevo: int
    referencia_tipo: TipoReferencia
    referencia_id: int | None
    usuario_id: int | None
    motivo: str | None
    creado_en: datetime


class FiltrosMovimiento(BaseModel):
    """Criterios para consultar el kardex."""

    variante_id: int | None = Field(default=None, gt=0)
    producto_id: int | None = Field(default=None, gt=0)
    tipo: TipoMovimiento | None = None
    desde: date | None = None
    hasta: date | None = None
    pagina: int = Field(default=1, ge=1)
    tamano: int = Field(default=25, ge=1, le=100)

    @model_validator(mode="after")
    def _validar_rango_fechas(self) -> "FiltrosMovimiento":
        if self.desde and self.hasta and self.desde > self.hasta:
            raise ValueError("La fecha inicial no puede ser posterior a la final")
        return self

    @property
    def offset(self) -> int:
        return (self.pagina - 1) * self.tamano
