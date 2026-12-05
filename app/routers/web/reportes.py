"""Vistas de reportes gerenciales."""

from datetime import date, timedelta

from fastapi import APIRouter, Query, Request

from app.dependencies import DB, SoloAdmin
from app.schemas.reporte import FiltrosReporteVentas
from app.services.servicio_reporte import ServicioReporte
from app.utils.plantillas import renderizar

router = APIRouter(prefix="/reportes", tags=["Reportes"])

DIAS_POR_DEFECTO = 30


def _rango_por_defecto(desde: date | None, hasta: date | None) -> tuple[date, date]:
    """Si no se indica rango, se consultan los ultimos 30 dias."""
    hasta_final = hasta or date.today()
    desde_final = desde or (hasta_final - timedelta(days=DIAS_POR_DEFECTO))
    return desde_final, hasta_final


@router.get("")
def indice_reportes(request: Request, db: DB, usuario: SoloAdmin):
    """Portada de reportes con el resumen del mes en curso."""
    desde, hasta = _rango_por_defecto(None, None)
    servicio = ServicioReporte(db)

    return renderizar(
        request,
        "reportes/indice.html",
        {
            "desde": desde,
            "hasta": hasta,
            "resumen": servicio.resumen_general(desde, hasta),
            "por_metodo": servicio.ventas_por_metodo_pago(desde, hasta),
            "por_categoria": servicio.ventas_por_categoria(desde, hasta),
        },
    )


@router.get("/ventas")
def reporte_ventas(
    request: Request,
    db: DB,
    usuario: SoloAdmin,
    desde: date | None = None,
    hasta: date | None = None,
    agrupacion: str = Query(default="dia"),
):
    """Reporte 1: ventas por fecha (por dia o por mes)."""
    desde, hasta = _rango_por_defecto(desde, hasta)
    filtros = FiltrosReporteVentas(desde=desde, hasta=hasta, agrupacion=agrupacion)

    servicio = ServicioReporte(db)
    filas = servicio.ventas_por_fecha(filtros)

    return renderizar(
        request,
        "reportes/ventas.html",
        {
            "filas": filas,
            "filtros": filtros,
            "total_periodo": servicio.total_periodo(filas),
            "resumen": servicio.resumen_general(desde, hasta),
        },
    )


@router.get("/mas-vendidos")
def reporte_mas_vendidos(
    request: Request,
    db: DB,
    usuario: SoloAdmin,
    desde: date | None = None,
    hasta: date | None = None,
    limite: int = Query(default=20, ge=1, le=100),
):
    """Reporte 2: ranking de productos por unidades netas vendidas."""
    desde, hasta = _rango_por_defecto(desde, hasta)

    return renderizar(
        request,
        "reportes/mas_vendidos.html",
        {
            "filas": ServicioReporte(db).productos_mas_vendidos(desde, hasta, limite),
            "desde": desde,
            "hasta": hasta,
            "limite": limite,
        },
    )


@router.get("/stock-critico")
def reporte_stock_critico(request: Request, db: DB, usuario: SoloAdmin):
    """Reporte 3: variantes que llegaron a su umbral de reposicion."""
    filas = ServicioReporte(db).stock_critico()

    return renderizar(
        request,
        "reportes/stock_critico.html",
        {
            "filas": filas,
            "agotados": [fila for fila in filas if fila.agotado],
        },
    )
