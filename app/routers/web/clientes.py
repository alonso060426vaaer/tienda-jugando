"""Vistas de clientes."""

from fastapi import APIRouter, Form, Query, Request, status
from fastapi.responses import RedirectResponse

from app.dependencies import DB, AdminOVendedor, SoloAdmin
from app.models.enums import TipoDocumento
from app.schemas.cliente import ClienteActualizar, ClienteCrear
from app.services.servicio_cliente import ServicioCliente
from app.utils.flash import AVISO, EXITO, flash
from app.utils.paginacion import MetadatosPagina
from app.utils.plantillas import renderizar

router = APIRouter(prefix="/clientes", tags=["Clientes"])


@router.get("")
def listar_clientes(
    request: Request,
    db: DB,
    usuario: AdminOVendedor,
    busqueda: str | None = Query(default=None, alias="q"),
    pagina: int = Query(default=1, ge=1),
):
    clientes, total = ServicioCliente(db).buscar(busqueda, pagina=pagina)

    return renderizar(
        request,
        "clientes/lista.html",
        {
            "clientes": clientes,
            "busqueda": busqueda or "",
            "paginacion": MetadatosPagina(pagina=pagina, tamano=20, total=total),
        },
    )


@router.post("")
def crear_cliente(
    request: Request,
    db: DB,
    usuario: AdminOVendedor,
    nombre_completo: str = Form(...),
    tipo_documento: TipoDocumento = Form(TipoDocumento.DNI),
    numero_documento: str = Form(""),
    email: str = Form(""),
    telefono: str = Form(""),
    direccion: str = Form(""),
):
    datos = ClienteCrear(
        nombre_completo=nombre_completo,
        tipo_documento=tipo_documento,
        numero_documento=numero_documento.strip() or None,
        email=email.strip() or None,
        telefono=telefono.strip() or None,
        direccion=direccion.strip() or None,
    )
    cliente = ServicioCliente(db).crear(datos)

    flash(request, f"Cliente '{cliente.nombre_completo}' registrado.", EXITO)
    return RedirectResponse("/clientes", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/{cliente_id}")
def actualizar_cliente(
    request: Request,
    db: DB,
    usuario: AdminOVendedor,
    cliente_id: int,
    nombre_completo: str = Form(...),
    tipo_documento: TipoDocumento = Form(TipoDocumento.DNI),
    numero_documento: str = Form(""),
    email: str = Form(""),
    telefono: str = Form(""),
    direccion: str = Form(""),
    activo: bool = Form(False),
):
    datos = ClienteActualizar(
        nombre_completo=nombre_completo,
        tipo_documento=tipo_documento,
        numero_documento=numero_documento.strip() or None,
        email=email.strip() or None,
        telefono=telefono.strip() or None,
        direccion=direccion.strip() or None,
        activo=activo,
    )
    cliente = ServicioCliente(db).actualizar(cliente_id, datos)

    flash(request, f"Cliente '{cliente.nombre_completo}' actualizado.", EXITO)
    return RedirectResponse("/clientes", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/{cliente_id}/eliminar")
def eliminar_cliente(request: Request, db: DB, usuario: SoloAdmin, cliente_id: int):
    """Solo prospera si el cliente no tiene ventas; si no, lo desactiva."""
    ServicioCliente(db).eliminar(cliente_id)

    flash(request, "Cliente eliminado.", AVISO)
    return RedirectResponse("/clientes", status_code=status.HTTP_303_SEE_OTHER)
