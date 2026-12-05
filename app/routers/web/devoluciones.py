"""Vistas de devoluciones."""

from fastapi import APIRouter, Form, Query, Request, status
from fastapi.responses import RedirectResponse

from app.dependencies import DB, AdminOVendedor
from app.exceptions import DevolucionInvalidaError
from app.schemas.devolucion import DevolucionCrear, ItemDevolucion
from app.services.servicio_devolucion import ServicioDevolucion
from app.services.servicio_venta import ServicioVenta
from app.utils.flash import EXITO, flash
from app.utils.paginacion import MetadatosPagina
from app.utils.plantillas import renderizar

router = APIRouter(prefix="/devoluciones", tags=["Devoluciones"])


@router.get("")
def listar_devoluciones(
    request: Request,
    db: DB,
    usuario: AdminOVendedor,
    pagina: int = Query(default=1, ge=1),
):
    devoluciones, total = ServicioDevolucion(db).listar(pagina=pagina)

    return renderizar(
        request,
        "devoluciones/lista.html",
        {
            "devoluciones": devoluciones,
            "paginacion": MetadatosPagina(pagina=pagina, tamano=20, total=total),
        },
    )


@router.get("/nueva/{venta_id}")
def formulario_devolucion(
    request: Request, db: DB, usuario: AdminOVendedor, venta_id: int
):
    """Formulario con las lineas que aun tienen unidades devolvibles."""
    venta = ServicioVenta(db).obtener(venta_id)

    return renderizar(
        request,
        "devoluciones/nueva.html",
        {
            "venta": venta,
            "lineas": [d for d in venta.detalles if d.cantidad_devolvible > 0],
        },
    )


@router.post("/nueva/{venta_id}")
async def registrar_devolucion(
    request: Request, db: DB, usuario: AdminOVendedor, venta_id: int, motivo: str = Form(...)
):
    """Procesa el formulario: toma las cantidades cantidad_<detalle_id>."""
    formulario = await request.form()

    items = [
        ItemDevolucion(detalle_venta_id=int(clave.removeprefix("cantidad_")), cantidad=int(valor))
        for clave, valor in formulario.items()
        if clave.startswith("cantidad_") and str(valor).strip().isdigit() and int(valor) > 0
    ]

    if not items:
        raise DevolucionInvalidaError("Indique al menos una unidad a devolver.")

    datos = DevolucionCrear(venta_id=venta_id, motivo=motivo, items=items)
    devolucion = ServicioDevolucion(db).registrar(usuario, datos)

    flash(
        request,
        f"Devolución {devolucion.codigo} registrada. El stock fue repuesto.",
        EXITO,
    )
    return RedirectResponse(
        f"/devoluciones/{devolucion.id}", status_code=status.HTTP_303_SEE_OTHER
    )


@router.get("/{devolucion_id}")
def ver_devolucion(request: Request, db: DB, usuario: AdminOVendedor, devolucion_id: int):
    devolucion = ServicioDevolucion(db).obtener(devolucion_id)
    return renderizar(request, "devoluciones/detalle.html", {"devolucion": devolucion})
