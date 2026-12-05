"""Vistas del carrito y del cierre de venta."""

from decimal import Decimal

from fastapi import APIRouter, Form, Request, status
from fastapi.responses import RedirectResponse

from app.dependencies import DB, AdminOVendedor
from app.models.enums import MetodoPago
from app.repositories.repo_variante import RepositorioVariante
from app.schemas.carrito import ItemCarritoAgregar
from app.security import destino_seguro
from app.schemas.venta import VentaConfirmar
from app.services.servicio_carrito import ServicioCarrito
from app.services.servicio_cliente import ServicioCliente
from app.services.servicio_venta import ServicioVenta
from app.utils.flash import AVISO, EXITO, flash
from app.utils.plantillas import renderizar

router = APIRouter(prefix="/carrito", tags=["Carrito"])


@router.get("")
def ver_carrito(request: Request, db: DB, usuario: AdminOVendedor, q: str = ""):
    """Punto de venta: buscar prendas, armar la venta y cobrar en una sola pantalla."""
    servicio = ServicioCarrito(db)
    carrito = servicio.obtener_actual(usuario)
    busqueda = q.strip()

    return renderizar(
        request,
        "carrito/ver.html",
        {
            "carrito": carrito,
            "resumen": servicio.calcular_resumen(carrito),
            "lineas_sin_stock": servicio.lineas_sin_stock(carrito),
            "clientes": ServicioCliente(db).buscar(tamano=100)[0],
            "busqueda": busqueda,
            "encontradas": RepositorioVariante(db).buscar(busqueda, limite=12) if busqueda else [],
        },
    )


@router.post("/agregar")
def agregar_al_carrito(
    request: Request,
    db: DB,
    usuario: AdminOVendedor,
    variante_id: int = Form(...),
    cantidad: int = Form(1),
    volver_a: str = Form("/carrito"),
):
    """Agrega una variante al carrito del vendedor."""
    datos = ItemCarritoAgregar(variante_id=variante_id, cantidad=cantidad)
    item = ServicioCarrito(db).agregar_item(usuario, datos)

    flash(request, f"Se agregó {item.variante.descripcion_corta} a la venta.", EXITO)
    return RedirectResponse(destino_seguro(volver_a, "/carrito"), status_code=status.HTTP_303_SEE_OTHER)


@router.post("/item/{item_id}/cantidad")
def cambiar_cantidad(
    request: Request,
    db: DB,
    usuario: AdminOVendedor,
    item_id: int,
    cantidad: int = Form(...),
):
    ServicioCarrito(db).actualizar_cantidad(usuario, item_id, cantidad)
    flash(request, "Cantidad actualizada.", EXITO)
    return RedirectResponse("/carrito", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/item/{item_id}/eliminar")
def quitar_item(request: Request, db: DB, usuario: AdminOVendedor, item_id: int):
    ServicioCarrito(db).eliminar_item(usuario, item_id)
    flash(request, "Prenda retirada de la venta.", AVISO)
    return RedirectResponse("/carrito", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/vaciar")
def vaciar_carrito(request: Request, db: DB, usuario: AdminOVendedor):
    ServicioCarrito(db).vaciar(usuario)
    flash(request, "La venta quedó vacía.", AVISO)
    return RedirectResponse("/carrito", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/cliente")
def asignar_cliente(
    request: Request,
    db: DB,
    usuario: AdminOVendedor,
    cliente_id: str = Form(""),
):
    """Vincula un cliente a la venta en curso. Vacio equivale a publico general."""
    identificador = int(cliente_id) if cliente_id.strip() else None
    ServicioCarrito(db).asignar_cliente(usuario, identificador)

    flash(request, "Cliente asignado a la venta.", EXITO)
    return RedirectResponse("/carrito", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/confirmar")
def confirmar_venta(
    request: Request,
    db: DB,
    usuario: AdminOVendedor,
    metodo_pago: MetodoPago = Form(MetodoPago.EFECTIVO),
    descuento_total: Decimal = Form(Decimal("0.00")),
    cliente_id: str = Form(""),
    observaciones: str = Form(""),
):
    """Cierra el carrito y emite el comprobante."""
    datos = VentaConfirmar(
        cliente_id=int(cliente_id) if cliente_id.strip() else None,
        metodo_pago=metodo_pago,
        descuento_total=descuento_total,
        observaciones=observaciones.strip() or None,
    )
    venta = ServicioVenta(db).confirmar_venta(usuario, datos)

    flash(request, f"Venta {venta.codigo} registrada correctamente.", EXITO)
    return RedirectResponse(
        f"/ventas/{venta.id}/comprobante", status_code=status.HTTP_303_SEE_OTHER
    )
