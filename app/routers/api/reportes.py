"""API de reportes (JSON)."""

from datetime import date

from fastapi import APIRouter, Query

from app.dependencies import DB, SoloAdmin
from app.schemas.reporte import (
    FiltrosReporteVentas,
    ProductoMasVendido,
    ResumenGeneral,
    StockCritico,
    VentasPorFecha,
)
from app.services.servicio_reporte import ServicioReporte

router = APIRouter(prefix="/api/reportes", tags=["API - Reportes"])


@router.get("/resumen", response_model=ResumenGeneral)
def resumen_general(
    db: DB, usuario: SoloAdmin, desde: date | None = None, hasta: date | None = None
):
    """Indicadores del panel: facturacion, IGV, ticket promedio, inventario."""
    return ServicioReporte(db).resumen_general(desde, hasta)


@router.get("/ventas", response_model=list[VentasPorFecha])
def ventas_por_fecha(
    db: DB,
    usuario: SoloAdmin,
    desde: date | None = None,
    hasta: date | None = None,
    agrupacion: str = Query(default="dia", pattern="^(dia|mes)$"),
    usuario_id: int | None = None,
):
    """Reporte 1: ventas agrupadas por dia o por mes."""
    filtros = FiltrosReporteVentas(
        desde=desde, hasta=hasta, agrupacion=agrupacion, usuario_id=usuario_id
    )
    return ServicioReporte(db).ventas_por_fecha(filtros)


@router.get("/mas-vendidos", response_model=list[ProductoMasVendido])
def productos_mas_vendidos(
    db: DB,
    usuario: SoloAdmin,
    desde: date | None = None,
    hasta: date | None = None,
    limite: int = Query(default=10, ge=1, le=100),
):
    """Reporte 2: ranking por unidades netas (vendidas menos devueltas)."""
    return ServicioReporte(db).productos_mas_vendidos(desde, hasta, limite)


@router.get("/stock-critico", response_model=list[StockCritico])
def stock_critico(db: DB, usuario: SoloAdmin, limite: int | None = None):
    """Reporte 3: variantes en o por debajo de su umbral de reposicion."""
    return ServicioReporte(db).stock_critico(limite)


@router.get("/metodos-pago")
def ventas_por_metodo_pago(
    db: DB, usuario: SoloAdmin, desde: date | None = None, hasta: date | None = None
):
    return ServicioReporte(db).ventas_por_metodo_pago(desde, hasta)


@router.get("/categorias")
def ventas_por_categoria(
    db: DB,
    usuario: SoloAdmin,
    desde: date | None = None,
    hasta: date | None = None,
    limite: int = Query(default=10, ge=1, le=50),
):
    return ServicioReporte(db).ventas_por_categoria(desde, hasta, limite)
