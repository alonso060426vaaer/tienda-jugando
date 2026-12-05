"""API de carrito, ventas y devoluciones (JSON)."""

from datetime import date

from fastapi import APIRouter, Query, status

from app.dependencies import DB, AdminOVendedor, SoloAdmin
from app.models.enums import EstadoVenta, MetodoPago
from app.schemas.carrito import (
    CarritoLeer,
    ItemCarritoActualizar,
    ItemCarritoAgregar,
    ResumenCarrito,
)
from app.schemas.common import Pagina, RespuestaMensaje
from app.schemas.devolucion import DevolucionCrear, DevolucionDetalle, DevolucionLeer
from app.schemas.venta import (
    AnulacionVenta,
    FiltrosVenta,
    VentaConfirmar,
    VentaDetalle,
    VentaLeer,
)
from app.services.servicio_carrito import ServicioCarrito
from app.services.servicio_devolucion import ServicioDevolucion
from app.services.servicio_venta import ServicioVenta

router = APIRouter(prefix="/api", tags=["API - Ventas"])


# ======================================================================
# Carrito
# ======================================================================
@router.get("/carrito", response_model=CarritoLeer)
def ver_carrito(db: DB, usuario: AdminOVendedor):
    return ServicioCarrito(db).obtener_o_crear(usuario)


@router.get("/carrito/resumen", response_model=ResumenCarrito)
def resumen_carrito(db: DB, usuario: AdminOVendedor):
    """Totales provisionales con el desglose de IGV."""
    servicio = ServicioCarrito(db)
    return servicio.calcular_resumen(servicio.obtener_actual(usuario))


@router.post("/carrito/items", response_model=CarritoLeer, status_code=status.HTTP_201_CREATED)
def agregar_item(db: DB, usuario: AdminOVendedor, datos: ItemCarritoAgregar):
    servicio = ServicioCarrito(db)
    servicio.agregar_item(usuario, datos)
    return servicio.obtener_o_crear(usuario)


@router.patch("/carrito/items/{item_id}", response_model=CarritoLeer)
def actualizar_item(
    db: DB, usuario: AdminOVendedor, item_id: int, datos: ItemCarritoActualizar
):
    servicio = ServicioCarrito(db)
    servicio.actualizar_cantidad(usuario, item_id, datos.cantidad)
    return servicio.obtener_o_crear(usuario)


@router.delete("/carrito/items/{item_id}", response_model=RespuestaMensaje)
def eliminar_item(db: DB, usuario: AdminOVendedor, item_id: int):
    ServicioCarrito(db).eliminar_item(usuario, item_id)
    return RespuestaMensaje(mensaje="Artículo retirado del carrito.")


@router.delete("/carrito", response_model=RespuestaMensaje)
def vaciar_carrito(db: DB, usuario: AdminOVendedor):
    ServicioCarrito(db).vaciar(usuario)
    return RespuestaMensaje(mensaje="Carrito vaciado.")


# ======================================================================
# Ventas
# ======================================================================
@router.post("/ventas", response_model=VentaDetalle, status_code=status.HTTP_201_CREATED)
def confirmar_venta(db: DB, usuario: AdminOVendedor, datos: VentaConfirmar):
    """Convierte el carrito en venta dentro de una transaccion atomica."""
    return ServicioVenta(db).confirmar_venta(usuario, datos)


@router.get("/ventas", response_model=Pagina[VentaLeer])
def listar_ventas(
    db: DB,
    usuario: AdminOVendedor,
    q: str | None = None,
    estado: EstadoVenta | None = None,
    metodo_pago: MetodoPago | None = None,
    desde: date | None = None,
    hasta: date | None = None,
    pagina: int = Query(default=1, ge=1),
    tamano: int = Query(default=20, ge=1, le=100),
):
    filtros = FiltrosVenta(
        busqueda=q,
        estado=estado,
        metodo_pago=metodo_pago,
        desde=desde,
        hasta=hasta,
        pagina=pagina,
        tamano=tamano,
        usuario_id=None if usuario.es_admin else usuario.id,
    )
    ventas, total = ServicioVenta(db).buscar(filtros)

    return Pagina.construir(
        items=[VentaLeer.model_validate(venta) for venta in ventas],
        total=total,
        pagina=pagina,
        tamano=tamano,
    )


@router.get("/ventas/{venta_id}", response_model=VentaDetalle)
def obtener_venta(db: DB, usuario: AdminOVendedor, venta_id: int):
    """Comprobante completo con su desglose de IGV."""
    return ServicioVenta(db).obtener(venta_id)


@router.post("/ventas/{venta_id}/anular", response_model=VentaLeer)
def anular_venta(db: DB, usuario: SoloAdmin, venta_id: int, datos: AnulacionVenta):
    """Anula la venta y repone todo el stock."""
    return ServicioVenta(db).anular_venta(venta_id, usuario, datos.motivo)


# ======================================================================
# Devoluciones
# ======================================================================
@router.post(
    "/devoluciones", response_model=DevolucionDetalle, status_code=status.HTTP_201_CREATED
)
def registrar_devolucion(db: DB, usuario: AdminOVendedor, datos: DevolucionCrear):
    """Registra la devolucion y repone el stock de forma atomica."""
    return ServicioDevolucion(db).registrar(usuario, datos)


@router.get("/devoluciones", response_model=Pagina[DevolucionLeer])
def listar_devoluciones(
    db: DB,
    usuario: AdminOVendedor,
    pagina: int = Query(default=1, ge=1),
    tamano: int = Query(default=20, ge=1, le=100),
):
    devoluciones, total = ServicioDevolucion(db).listar(pagina=pagina, tamano=tamano)

    return Pagina.construir(
        items=[DevolucionLeer.model_validate(d) for d in devoluciones],
        total=total,
        pagina=pagina,
        tamano=tamano,
    )


@router.get("/devoluciones/{devolucion_id}", response_model=DevolucionDetalle)
def obtener_devolucion(db: DB, usuario: AdminOVendedor, devolucion_id: int):
    return ServicioDevolucion(db).obtener(devolucion_id)
