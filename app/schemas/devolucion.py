"""Esquemas de devolucion."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import EsquemaBase


class ItemDevolucion(BaseModel):
    """Una linea de la venta y cuantas unidades se devuelven de ella."""

    detalle_venta_id: int = Field(gt=0)
    cantidad: int = Field(gt=0, le=999)


class DevolucionCrear(BaseModel):
    """Solicitud de devolucion sobre una venta existente."""

    venta_id: int = Field(gt=0)
    motivo: str = Field(min_length=3, max_length=500)
    items: list[ItemDevolucion] = Field(min_length=1)

    @field_validator("items")
    @classmethod
    def _sin_lineas_repetidas(cls, valor: list[ItemDevolucion]) -> list[ItemDevolucion]:
        identificadores = [item.detalle_venta_id for item in valor]
        if len(identificadores) != len(set(identificadores)):
            raise ValueError("No se puede repetir la misma linea de venta en una devolucion")
        return valor


class DetalleDevolucionLeer(EsquemaBase):
    id: int
    detalle_venta_id: int
    variante_id: int
    cantidad: int
    precio_unitario: Decimal
    total_linea: Decimal


class DevolucionLeer(EsquemaBase):
    id: int
    codigo: str
    venta_id: int
    usuario_id: int
    fecha: datetime
    motivo: str | None
    total_devuelto: Decimal


class DevolucionDetalle(DevolucionLeer):
    detalles: list[DetalleDevolucionLeer] = Field(default_factory=list)
