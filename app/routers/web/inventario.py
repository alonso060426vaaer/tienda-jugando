"""Vistas de inventario: ingresos, ajustes y kardex."""

from fastapi import APIRouter, Form, Query, Request, status
from fastapi.responses import RedirectResponse

from app.dependencies import DB, SoloAdmin
from app.models.enums import TipoMovimiento
from app.schemas.inventario import AjusteStock, FiltrosMovimiento, IngresoStock
from app.services.servicio_inventario import ServicioInventario
from app.services.servicio_variante import ServicioVariante
from app.utils.flash import AVISO, EXITO, flash
from app.utils.paginacion import MetadatosPagina
from app.utils.plantillas import renderizar

router = APIRouter(prefix="/inventario", tags=["Inventario"])


@router.get("")
def ver_inventario(
    request: Request,
    db: DB,
    usuario: SoloAdmin,
    tipo: TipoMovimiento | None = None,
    variante_id: int | None = None,
    pagina: int = Query(default=1, ge=1),
):
    """Bitacora completa de movimientos, con filtros."""
    filtros = FiltrosMovimiento(tipo=tipo, variante_id=variante_id, pagina=pagina)
    servicio = ServicioInventario(db)
    movimientos, total = servicio.listar_movimientos(filtros)

    return renderizar(
        request,
        "admin/inventario.html",
        {
            "movimientos": movimientos,
            "filtros": filtros,
            "stock_critico": servicio.listar_stock_critico(limite=10),
            "paginacion": MetadatosPagina(
                pagina=filtros.pagina, tamano=filtros.tamano, total=total
            ),
        },
    )


@router.get("/variante/{variante_id}")
def ver_kardex(request: Request, db: DB, usuario: SoloAdmin, variante_id: int):
    """Historico completo de una variante."""
    return renderizar(
        request,
        "admin/kardex.html",
        {
            "variante": ServicioVariante(db).obtener(variante_id),
            "movimientos": ServicioInventario(db).kardex_variante(variante_id),
        },
    )


@router.post("/ingresar")
def ingresar_stock(
    request: Request,
    db: DB,
    usuario: SoloAdmin,
    variante_id: int = Form(...),
    cantidad: int = Form(...),
    motivo: str = Form(""),
    volver_a: str = Form("/inventario"),
):
    """Entrada manual de mercaderia."""
    datos = IngresoStock(
        variante_id=variante_id,
        cantidad=cantidad,
        tipo=TipoMovimiento.COMPRA,
        motivo=motivo.strip() or None,
    )
    movimiento = ServicioInventario(db).ingresar_stock(datos, usuario)

    flash(
        request,
        f"Ingresaron {cantidad} unidad(es). Stock actual: {movimiento.stock_nuevo}.",
        EXITO,
    )
    return RedirectResponse(volver_a, status_code=status.HTTP_303_SEE_OTHER)


@router.post("/ajustar")
def ajustar_stock(
    request: Request,
    db: DB,
    usuario: SoloAdmin,
    variante_id: int = Form(...),
    stock_real: int = Form(...),
    motivo: str = Form(...),
    volver_a: str = Form("/inventario"),
):
    """Ajuste tras conteo fisico."""
    datos = AjusteStock(variante_id=variante_id, stock_real=stock_real, motivo=motivo)
    movimiento = ServicioInventario(db).ajustar_stock(datos, usuario)

    if movimiento is None:
        flash(request, "El conteo coincide con el sistema. No hubo ajuste.", AVISO)
    else:
        flash(
            request,
            f"Ajuste registrado: {movimiento.stock_anterior} -> {movimiento.stock_nuevo}.",
            EXITO,
        )

    return RedirectResponse(volver_a, status_code=status.HTTP_303_SEE_OTHER)
