"""Esquemas de los reportes gerenciales."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

AGRUPACIONES_VALIDAS = ("dia", "mes")


class RangoFechas(BaseModel):
    """Rango de consulta comun a todos los reportes."""

    desde: date | None = None
    hasta: date | None = None

    @model_validator(mode="after")
    def _validar_rango(self) -> "RangoFechas":
        if self.desde and self.hasta and self.desde > self.hasta:
            raise ValueError("La fecha inicial no puede ser posterior a la final")
        return self


class FiltrosReporteVentas(RangoFechas):
    agrupacion: str = Field(default="dia")
    usuario_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _validar_agrupacion(self) -> "FiltrosReporteVentas":
        if self.agrupacion not in AGRUPACIONES_VALIDAS:
            self.agrupacion = "dia"
        return self


class VentasPorFecha(BaseModel):
    """Una fila del reporte de ventas por periodo."""

    periodo: str
    cantidad_ventas: int
    articulos: int
    total: Decimal


class ProductoMasVendido(BaseModel):
    """Una fila del ranking de productos."""

    variante_id: int
    sku: str
    producto: str
    talla: str
    color: str
    unidades_vendidas: int
    total_facturado: Decimal


class StockCritico(BaseModel):
    """Una fila del reporte de reposicion."""

    variante_id: int
    sku: str
    producto: str
    categoria: str
    talla: str
    color: str
    stock: int
    stock_minimo: int
    precio: Decimal

    @property
    def agotado(self) -> bool:
        return self.stock == 0

    @property
    def faltante(self) -> int:
        """Unidades que faltan para volver al umbral minimo."""
        return max(0, self.stock_minimo - self.stock)


class ResumenGeneral(BaseModel):
    """Tarjetas del panel principal."""

    total_ventas: int
    total_facturado: Decimal
    total_igv: Decimal
    ticket_promedio: Decimal
    articulos_vendidos: int
    total_devoluciones: int
    total_devuelto: Decimal
    productos_activos: int
    variantes_criticas: int
    valor_inventario: Decimal
