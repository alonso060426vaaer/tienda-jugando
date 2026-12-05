"""Pruebas del servicio de ventas: el flujo mas critico del sistema."""

from decimal import Decimal

import pytest

from app.config import config
from app.exceptions import (
    CarritoVacioError,
    ReglaNegocioError,
    StockInsuficienteError,
)
from app.models.enums import EstadoCarrito, EstadoVenta, MetodoPago, TipoMovimiento
from app.models.movimiento_inventario import MovimientoInventario
from app.models.venta import Venta
from app.schemas.venta import VentaConfirmar
from app.services.servicio_venta import ServicioVenta


def test_venta_descuenta_stock_y_registra_movimiento(db, vendedor, variante, carrito_con):
    """Confirmar una venta baja el stock y deja su rastro en el kardex."""
    carrito_con([(variante, 3)])
    stock_inicial = variante.stock

    venta = ServicioVenta(db).confirmar_venta(vendedor, VentaConfirmar())

    db.refresh(variante)
    assert variante.stock == stock_inicial - 3

    movimientos = db.query(MovimientoInventario).all()
    assert len(movimientos) == 1
    assert movimientos[0].tipo == TipoMovimiento.VENTA
    assert movimientos[0].cantidad == -3
    assert movimientos[0].stock_anterior == stock_inicial
    assert movimientos[0].stock_nuevo == stock_inicial - 3
    assert movimientos[0].referencia_id == venta.id


def test_venta_calcula_igv_desglosado_hacia_atras(db, vendedor, crear_variante, carrito_con):
    """El precio incluye IGV: base + IGV debe reconstruir el total exacto."""
    variante = crear_variante(precio="118.00", stock=5)
    carrito_con([(variante, 1)])

    venta = ServicioVenta(db).confirmar_venta(vendedor, VentaConfirmar())

    assert venta.total == Decimal("118.00")
    assert venta.igv == Decimal("18.00")
    assert venta.base_imponible == Decimal("100.00")
    # Invariante que nunca puede romperse.
    assert venta.base_imponible + venta.igv == venta.total
    assert venta.tasa_igv == config.tasa_igv


def test_venta_aplica_descuento_global_y_lo_reparte(db, vendedor, crear_variante, carrito_con):
    """El descuento baja el total y se distribuye entre las lineas."""
    primera = crear_variante(sku="A-001", precio="100.00", stock=5)
    segunda = crear_variante(
        sku="B-001", color="Blanco", precio="100.00", stock=5
    )
    carrito_con([(primera, 1), (segunda, 1)])

    datos = VentaConfirmar(descuento_total=Decimal("20.00"))
    venta = ServicioVenta(db).confirmar_venta(vendedor, datos)

    assert venta.total_bruto == Decimal("200.00")
    assert venta.descuento_total == Decimal("20.00")
    assert venta.total == Decimal("180.00")
    assert venta.base_imponible + venta.igv == venta.total

    # La suma de los descuentos por linea coincide con el descuento global.
    suma_descuentos = sum(detalle.descuento for detalle in venta.detalles)
    assert suma_descuentos == Decimal("20.00")

    suma_lineas = sum(detalle.total_linea for detalle in venta.detalles)
    assert suma_lineas == venta.total


def test_venta_sin_stock_suficiente_falla(db, vendedor, crear_variante, carrito_con):
    """Regla dura: no se vende lo que no hay."""
    variante = crear_variante(stock=2)
    carrito_con([(variante, 5)])

    with pytest.raises(StockInsuficienteError) as error:
        ServicioVenta(db).confirmar_venta(vendedor, VentaConfirmar())

    assert error.value.solicitado == 5
    assert error.value.disponible == 2


def test_venta_fallida_no_deja_rastro(db, vendedor, crear_variante, carrito_con):
    """Rollback completo: si una linea falla, ninguna otra se aplica."""
    con_stock = crear_variante(sku="OK-001", stock=10)
    sin_stock = crear_variante(sku="NO-001", color="Blanco", stock=1)

    carrito_con([(con_stock, 2), (sin_stock, 99)])

    stock_previo = con_stock.stock

    with pytest.raises(StockInsuficienteError):
        ServicioVenta(db).confirmar_venta(vendedor, VentaConfirmar())

    db.refresh(con_stock)
    db.refresh(sin_stock)

    # Nada se movio: ni stock, ni venta, ni movimientos.
    assert con_stock.stock == stock_previo
    assert sin_stock.stock == 1
    assert db.query(Venta).count() == 0
    assert db.query(MovimientoInventario).count() == 0


def test_venta_con_carrito_vacio_falla(db, vendedor):
    with pytest.raises(CarritoVacioError):
        ServicioVenta(db).confirmar_venta(vendedor, VentaConfirmar())


def test_descuento_mayor_al_total_falla(db, vendedor, crear_variante, carrito_con):
    variante = crear_variante(precio="50.00", stock=5)
    carrito_con([(variante, 1)])

    datos = VentaConfirmar(descuento_total=Decimal("999.00"))
    with pytest.raises(ReglaNegocioError):
        ServicioVenta(db).confirmar_venta(vendedor, datos)

    assert db.query(Venta).count() == 0


def test_venta_guarda_snapshot_historico(db, vendedor, variante, carrito_con):
    """Cambiar el producto despues no altera el comprobante emitido."""
    carrito_con([(variante, 1)])
    venta = ServicioVenta(db).confirmar_venta(vendedor, VentaConfirmar())

    detalle = venta.detalles[0]
    assert detalle.sku_snapshot == variante.sku
    assert detalle.nombre_producto_snapshot == variante.producto.nombre
    assert detalle.color_snapshot == variante.color

    # Se renombra el producto y se cambia el SKU.
    variante.producto.nombre = "Nombre Cambiado"
    variante.sku = "SKU-NUEVO"
    db.commit()

    db.refresh(detalle)
    assert detalle.nombre_producto_snapshot != "Nombre Cambiado"
    assert detalle.sku_snapshot != "SKU-NUEVO"


def test_venta_cierra_el_carrito(db, vendedor, variante, carrito_con):
    carrito = carrito_con([(variante, 1)])
    ServicioVenta(db).confirmar_venta(vendedor, VentaConfirmar())

    db.refresh(carrito)
    assert carrito.estado == EstadoCarrito.CONVERTIDO


def test_codigos_de_venta_son_correlativos_y_unicos(db, vendedor, crear_variante, carrito_con):
    variante = crear_variante(stock=50)
    servicio = ServicioVenta(db)
    codigos = []

    for _ in range(3):
        carrito_con([(variante, 1)])
        codigos.append(servicio.confirmar_venta(vendedor, VentaConfirmar()).codigo)

    assert len(set(codigos)) == 3
    assert all(codigo.startswith(config.serie_venta) for codigo in codigos)


def test_anular_venta_repone_todo_el_stock(db, admin, vendedor, variante, carrito_con):
    carrito_con([(variante, 4)])
    servicio = ServicioVenta(db)
    venta = servicio.confirmar_venta(vendedor, VentaConfirmar())

    db.refresh(variante)
    stock_tras_venta = variante.stock

    servicio.anular_venta(venta.id, admin, "Error de digitacion")

    db.refresh(variante)
    db.refresh(venta)

    assert variante.stock == stock_tras_venta + 4
    assert venta.estado == EstadoVenta.ANULADA

    movimientos = db.query(MovimientoInventario).all()
    assert any(m.tipo == TipoMovimiento.ANULACION for m in movimientos)


def test_metodo_de_pago_se_guarda(db, vendedor, variante, carrito_con):
    carrito_con([(variante, 1)])
    datos = VentaConfirmar(metodo_pago=MetodoPago.YAPE)

    venta = ServicioVenta(db).confirmar_venta(vendedor, datos)
    assert venta.metodo_pago == MetodoPago.YAPE
