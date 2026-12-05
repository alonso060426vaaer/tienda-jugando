"""API de inventario (JSON)."""

from datetime import date

from fastapi import APIRouter, Query, status

from app.dependencies import DB, AdminOVendedor, SoloAdmin
from app.models.enums import TipoMovimiento
from app.schemas.common import Pagina
from app.schemas.inventario import (
    AjusteStock,
    FiltrosMovimiento,
    IngresoStock,
    MovimientoLeer,
)
from app.schemas.reporte import StockCritico
from app.services.servicio_inventario import ServicioInventario
from app.services.servicio_reporte import ServicioReporte

router = APIRouter(prefix="/api/inventario", tags=["API - Inventario"])


@router.get("/movimientos", response_model=Pagina[MovimientoLeer])
def listar_movimientos(
    db: DB,
    usuario: AdminOVendedor,
    variante_id: int | None = None,
    producto_id: int | None = None,
    tipo: TipoMovimiento | None = None,
    desde: date | None = None,
    hasta: date | None = None,
    pagina: int = Query(default=1, ge=1),
    tamano: int = Query(default=25, ge=1, le=100),
):
    """Kardex general con filtros."""
    filtros = FiltrosMovimiento(
        variante_id=variante_id,
        producto_id=producto_id,
        tipo=tipo,
        desde=desde,
        hasta=hasta,
        pagina=pagina,
        tamano=tamano,
    )
    movimientos, total = ServicioInventario(db).listar_movimientos(filtros)

    return Pagina.construir(
        items=[MovimientoLeer.model_validate(m) for m in movimientos],
        total=total,
        pagina=pagina,
        tamano=tamano,
    )


@router.get("/variantes/{variante_id}/kardex", response_model=list[MovimientoLeer])
def kardex_variante(
    db: DB,
    usuario: AdminOVendedor,
    variante_id: int,
    limite: int = Query(default=50, ge=1, le=200),
):
    return ServicioInventario(db).kardex_variante(variante_id, limite)


@router.post("/ingresos", response_model=MovimientoLeer, status_code=status.HTTP_201_CREATED)
def ingresar_stock(db: DB, usuario: SoloAdmin, datos: IngresoStock):
    """Entrada manual de mercaderia."""
    return ServicioInventario(db).ingresar_stock(datos, usuario)


@router.post("/ajustes", response_model=MovimientoLeer | None)
def ajustar_stock(db: DB, usuario: SoloAdmin, datos: AjusteStock):
    """Ajuste por conteo fisico. Devuelve null si no hubo diferencia."""
    return ServicioInventario(db).ajustar_stock(datos, usuario)


@router.get("/stock-critico", response_model=list[StockCritico])
def stock_critico(db: DB, usuario: AdminOVendedor):
    return ServicioReporte(db).stock_critico()
