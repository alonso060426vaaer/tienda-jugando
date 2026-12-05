"""Pruebas del servicio de devoluciones: reposicion de stock."""

from decimal import Decimal

import pytest

from app.exceptions import DevolucionInvalidaError
from app.models.enums import EstadoVenta, TipoMovimiento, TipoReferencia
from app.models.movimiento_inventario import MovimientoInventario
from app.schemas.devolucion import DevolucionCrear, ItemDevolucion
from app.schemas.venta import VentaConfirmar
from app.services.servicio_devolucion import ServicioDevolucion
from app.services.servicio_venta import ServicioVenta


@pytest.fixture
def venta_hecha(db, vendedor, crear_variante, carrito_con):
    """Venta de 5 unidades a 50.00, lista para devolver."""
    variante = crear_variante(precio="50.00", stock=20)
    carrito_con([(variante, 5)])
    venta = ServicioVenta(db).confirmar_venta(vendedor, VentaConfirmar())
    return venta, variante


def test_devolucion_parcial_repone_stock(db, vendedor, venta_hecha):
    venta, variante = venta_hecha
    db.refresh(variante)
    stock_tras_venta = variante.stock

    datos = DevolucionCrear(
        venta_id=venta.id,
        motivo="La talla no le quedo al cliente",
        items=[ItemDevolucion(detalle_venta_id=venta.detalles[0].id, cantidad=2)],
    )
    devolucion = ServicioDevolucion(db).registrar(vendedor, datos)

    db.refresh(variante)
    assert variante.stock == stock_tras_venta + 2
    assert devolucion.total_devuelto == Decimal("100.00")


def test_devolucion_parcial_marca_la_venta(db, vendedor, venta_hecha):
    venta, _ = venta_hecha

    datos = DevolucionCrear(
        venta_id=venta.id,
        motivo="Prenda con falla",
        items=[ItemDevolucion(detalle_venta_id=venta.detalles[0].id, cantidad=2)],
    )
    ServicioDevolucion(db).registrar(vendedor, datos)

    db.refresh(venta)
    assert venta.estado == EstadoVenta.DEVUELTA_PARCIAL
    assert venta.detalles[0].cantidad_devuelta == 2
    assert venta.detalles[0].cantidad_devolvible == 3


def test_devolucion_total_marca_la_venta_como_devuelta(db, vendedor, venta_hecha):
    venta, _ = venta_hecha

    datos = DevolucionCrear(
        venta_id=venta.id,
        motivo="El cliente se arrepintio",
        items=[ItemDevolucion(detalle_venta_id=venta.detalles[0].id, cantidad=5)],
    )
    ServicioDevolucion(db).registrar(vendedor, datos)

    db.refresh(venta)
    assert venta.estado == EstadoVenta.DEVUELTA
    assert venta.detalles[0].totalmente_devuelto


def test_devolucion_genera_movimiento_de_entrada(db, vendedor, venta_hecha):
    venta, _ = venta_hecha

    datos = DevolucionCrear(
        venta_id=venta.id,
        motivo="Talla equivocada",
        items=[ItemDevolucion(detalle_venta_id=venta.detalles[0].id, cantidad=1)],
    )
    devolucion = ServicioDevolucion(db).registrar(vendedor, datos)

    movimientos = (
        db.query(MovimientoInventario)
        .filter(MovimientoInventario.tipo == TipoMovimiento.DEVOLUCION)
        .all()
    )

    assert len(movimientos) == 1
    assert movimientos[0].cantidad == 1
    assert movimientos[0].referencia_tipo == TipoReferencia.DEVOLUCION
    assert movimientos[0].referencia_id == devolucion.id


def test_no_se_puede_devolver_mas_de_lo_vendido(db, vendedor, venta_hecha):
    venta, variante = venta_hecha
    db.refresh(variante)
    stock_previo = variante.stock

    datos = DevolucionCrear(
        venta_id=venta.id,
        motivo="Intento invalido",
        items=[ItemDevolucion(detalle_venta_id=venta.detalles[0].id, cantidad=99)],
    )

    with pytest.raises(DevolucionInvalidaError):
        ServicioDevolucion(db).registrar(vendedor, datos)

    # Nada se movio.
    db.refresh(variante)
    assert variante.stock == stock_previo
    assert venta.detalles[0].cantidad_devuelta == 0


def test_dos_devoluciones_no_superan_lo_vendido(db, vendedor, venta_hecha):
    """La segunda devolucion respeta lo que ya se devolvio en la primera."""
    venta, _ = venta_hecha
    servicio = ServicioDevolucion(db)
    detalle_id = venta.detalles[0].id

    servicio.registrar(
        vendedor,
        DevolucionCrear(
            venta_id=venta.id,
            motivo="Primera devolucion",
            items=[ItemDevolucion(detalle_venta_id=detalle_id, cantidad=3)],
        ),
    )

    with pytest.raises(DevolucionInvalidaError):
        servicio.registrar(
            vendedor,
            DevolucionCrear(
                venta_id=venta.id,
                motivo="Segunda devolucion excesiva",
                items=[ItemDevolucion(detalle_venta_id=detalle_id, cantidad=3)],
            ),
        )


def test_no_se_devuelve_una_linea_de_otra_venta(db, vendedor, venta_hecha, crear_variante, carrito_con):
    venta, _ = venta_hecha

    otra_variante = crear_variante(sku="OTRO-001", color="Blanco", stock=10)
    carrito_con([(otra_variante, 1)])
    otra_venta = ServicioVenta(db).confirmar_venta(vendedor, VentaConfirmar())

    datos = DevolucionCrear(
        venta_id=venta.id,
        motivo="Linea que no corresponde",
        items=[ItemDevolucion(detalle_venta_id=otra_venta.detalles[0].id, cantidad=1)],
    )

    with pytest.raises(DevolucionInvalidaError):
        ServicioDevolucion(db).registrar(vendedor, datos)


def test_venta_devuelta_no_admite_mas_devoluciones(db, vendedor, venta_hecha):
    venta, _ = venta_hecha
    servicio = ServicioDevolucion(db)

    servicio.registrar(
        vendedor,
        DevolucionCrear(
            venta_id=venta.id,
            motivo="Devolucion total",
            items=[ItemDevolucion(detalle_venta_id=venta.detalles[0].id, cantidad=5)],
        ),
    )

    with pytest.raises(DevolucionInvalidaError):
        servicio.registrar(
            vendedor,
            DevolucionCrear(
                venta_id=venta.id,
                motivo="Intento posterior",
                items=[ItemDevolucion(detalle_venta_id=venta.detalles[0].id, cantidad=1)],
            ),
        )


def test_devolucion_usa_el_precio_neto_con_descuento(db, vendedor, crear_variante, carrito_con):
    """Si la venta tuvo descuento, se devuelve lo realmente cobrado."""
    variante = crear_variante(precio="100.00", stock=10)
    carrito_con([(variante, 2)])

    venta = ServicioVenta(db).confirmar_venta(
        vendedor, VentaConfirmar(descuento_total=Decimal("20.00"))
    )

    # Se cobraron 180.00 por 2 unidades: 90.00 cada una.
    datos = DevolucionCrear(
        venta_id=venta.id,
        motivo="Devolucion de una unidad",
        items=[ItemDevolucion(detalle_venta_id=venta.detalles[0].id, cantidad=1)],
    )
    devolucion = ServicioDevolucion(db).registrar(vendedor, datos)

    assert devolucion.total_devuelto == Decimal("90.00")
