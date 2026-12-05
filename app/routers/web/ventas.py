"""Vistas de ventas: historico, comprobante y anulacion."""

from datetime import date

from fastapi import APIRouter, Form, Query, Request, status
from fastapi.responses import RedirectResponse

from app.dependencies import DB, AdminOVendedor, SoloAdmin
from app.models.enums import EstadoVenta, MetodoPago
from app.schemas.venta import AnulacionVenta, FiltrosVenta
from app.services.servicio_devolucion import ServicioDevolucion
from app.services.servicio_venta import ServicioVenta
from app.utils.flash import AVISO, flash
from app.utils.paginacion import MetadatosPagina
from app.utils.plantillas import renderizar

router = APIRouter(prefix="/ventas", tags=["Ventas"])


@router.get("")
def listar_ventas(
    request: Request,
    db: DB,
    usuario: AdminOVendedor,
    busqueda: str | None = Query(default=None, alias="q"),
    estado: EstadoVenta | None = None,
    metodo_pago: MetodoPago | None = None,
    desde: date | None = None,
    hasta: date | None = None,
    pagina: int = Query(default=1, ge=1),
):
    """Historico de ventas. El vendedor solo ve las suyas."""
    filtros = FiltrosVenta(
        busqueda=busqueda,
        estado=estado,
        metodo_pago=metodo_pago,
        desde=desde,
        hasta=hasta,
        pagina=pagina,
        # Un vendedor no accede a las ventas de sus companeros.
        usuario_id=None if usuario.es_admin else usuario.id,
    )
    ventas, total = ServicioVenta(db).buscar(filtros)

    return renderizar(
        request,
        "ventas/lista.html",
        {
            "ventas": ventas,
            "filtros": filtros,
            "paginacion": MetadatosPagina(
                pagina=filtros.pagina, tamano=filtros.tamano, total=total
            ),
        },
    )


@router.get("/{venta_id}/comprobante")
def ver_comprobante(request: Request, db: DB, usuario: AdminOVendedor, venta_id: int):
    """Comprobante con el desglose de base imponible, IGV y descuentos."""
    venta = ServicioVenta(db).obtener(venta_id)

    return renderizar(
        request,
        "ventas/comprobante.html",
        {
            "venta": venta,
            "devoluciones": ServicioDevolucion(db).listar_por_venta(venta_id),
        },
    )


@router.post("/{venta_id}/anular")
def anular_venta(
    request: Request,
    db: DB,
    usuario: SoloAdmin,
    venta_id: int,
    motivo: str = Form(...),
):
    """Anulacion completa. Solo el administrador puede hacerlo."""
    venta = ServicioVenta(db).anular_venta(venta_id, usuario, AnulacionVenta(motivo=motivo).motivo)

    flash(request, f"Venta {venta.codigo} anulada. El stock fue repuesto.", AVISO)
    return RedirectResponse(
        f"/ventas/{venta_id}/comprobante", status_code=status.HTTP_303_SEE_OTHER
    )
