"""API de clientes (JSON)."""

from fastapi import APIRouter, Query, status

from app.dependencies import DB, AdminOVendedor, SoloAdmin
from app.schemas.cliente import ClienteActualizar, ClienteCrear, ClienteLeer
from app.schemas.common import Pagina, RespuestaMensaje
from app.services.servicio_cliente import ServicioCliente

router = APIRouter(prefix="/api/clientes", tags=["API - Clientes"])


@router.get("", response_model=Pagina[ClienteLeer])
def listar_clientes(
    db: DB,
    usuario: AdminOVendedor,
    q: str | None = None,
    pagina: int = Query(default=1, ge=1),
    tamano: int = Query(default=20, ge=1, le=100),
):
    clientes, total = ServicioCliente(db).buscar(q, pagina=pagina, tamano=tamano)

    return Pagina.construir(
        items=[ClienteLeer.model_validate(cliente) for cliente in clientes],
        total=total,
        pagina=pagina,
        tamano=tamano,
    )


@router.post("", response_model=ClienteLeer, status_code=status.HTTP_201_CREATED)
def crear_cliente(db: DB, usuario: AdminOVendedor, datos: ClienteCrear):
    return ServicioCliente(db).crear(datos)


@router.get("/{cliente_id}", response_model=ClienteLeer)
def obtener_cliente(db: DB, usuario: AdminOVendedor, cliente_id: int):
    return ServicioCliente(db).obtener(cliente_id)


@router.patch("/{cliente_id}", response_model=ClienteLeer)
def actualizar_cliente(
    db: DB, usuario: AdminOVendedor, cliente_id: int, datos: ClienteActualizar
):
    return ServicioCliente(db).actualizar(cliente_id, datos)


@router.delete("/{cliente_id}", response_model=RespuestaMensaje)
def eliminar_cliente(db: DB, usuario: SoloAdmin, cliente_id: int):
    """Responde 422 si el cliente tiene ventas; en ese caso queda desactivado."""
    ServicioCliente(db).eliminar(cliente_id)
    return RespuestaMensaje(mensaje="Cliente eliminado.")
