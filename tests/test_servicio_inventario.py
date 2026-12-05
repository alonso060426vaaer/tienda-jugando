"""Pruebas del servicio de inventario: el unico que toca el stock."""

import pytest

from app.exceptions import RecursoNoEncontradoError, StockInsuficienteError
from app.models.enums import TipoMovimiento, TipoReferencia
from app.models.movimiento_inventario import MovimientoInventario
from app.schemas.inventario import AjusteStock, IngresoStock
from app.services.servicio_inventario import ServicioInventario


def test_entrada_suma_stock_y_registra_movimiento(db, admin, crear_variante):
    variante = crear_variante(stock=10)
    servicio = ServicioInventario(db)

    movimiento = servicio.registrar_entrada(
        variante=variante, cantidad=15, usuario_id=admin.id, motivo="Compra"
    )
    db.commit()

    assert variante.stock == 25
    assert movimiento.cantidad == 15
    assert movimiento.stock_anterior == 10
    assert movimiento.stock_nuevo == 25


def test_salida_resta_stock(db, admin, crear_variante):
    variante = crear_variante(stock=10)
    servicio = ServicioInventario(db)

    movimiento = servicio.registrar_salida(
        variante=variante, cantidad=4, usuario_id=admin.id
    )
    db.commit()

    assert variante.stock == 6
    # La cantidad se guarda con signo negativo: es una salida.
    assert movimiento.cantidad == -4


def test_salida_mayor_al_stock_falla(db, admin, crear_variante):
    """Regla dura: el stock nunca queda negativo."""
    variante = crear_variante(stock=3)

    with pytest.raises(StockInsuficienteError):
        ServicioInventario(db).registrar_salida(
            variante=variante, cantidad=10, usuario_id=admin.id
        )


def test_movimiento_de_cantidad_cero_es_invalido(db, admin, crear_variante):
    variante = crear_variante(stock=5)

    with pytest.raises(ValueError):
        ServicioInventario(db).registrar_movimiento(
            variante=variante,
            tipo=TipoMovimiento.AJUSTE,
            cantidad=0,
            usuario_id=admin.id,
        )


def test_ingreso_manual_confirma_la_transaccion(db, admin, crear_variante):
    variante = crear_variante(stock=0)
    datos = IngresoStock(variante_id=variante.id, cantidad=20, motivo="Compra inicial")

    movimiento = ServicioInventario(db).ingresar_stock(datos, admin)

    db.refresh(variante)
    assert variante.stock == 20
    assert movimiento.tipo == TipoMovimiento.COMPRA
    assert movimiento.referencia_tipo == TipoReferencia.MANUAL


def test_ingreso_a_variante_inexistente_falla(db, admin):
    datos = IngresoStock(variante_id=9999, cantidad=5)

    with pytest.raises(RecursoNoEncontradoError):
        ServicioInventario(db).ingresar_stock(datos, admin)


def test_ajuste_a_la_baja_registra_la_diferencia(db, admin, crear_variante):
    """Conteo fisico menor al del sistema: se registra el faltante."""
    variante = crear_variante(stock=20)
    datos = AjusteStock(variante_id=variante.id, stock_real=17, motivo="Conteo fisico")

    movimiento = ServicioInventario(db).ajustar_stock(datos, admin)

    db.refresh(variante)
    assert variante.stock == 17
    assert movimiento.cantidad == -3
    assert movimiento.tipo == TipoMovimiento.AJUSTE


def test_ajuste_al_alza_registra_el_sobrante(db, admin, crear_variante):
    variante = crear_variante(stock=10)
    datos = AjusteStock(variante_id=variante.id, stock_real=14, motivo="Conteo fisico")

    movimiento = ServicioInventario(db).ajustar_stock(datos, admin)

    db.refresh(variante)
    assert variante.stock == 14
    assert movimiento.cantidad == 4


def test_ajuste_sin_diferencia_no_genera_movimiento(db, admin, crear_variante):
    variante = crear_variante(stock=10)
    datos = AjusteStock(variante_id=variante.id, stock_real=10, motivo="Conteo fisico")

    movimiento = ServicioInventario(db).ajustar_stock(datos, admin)

    assert movimiento is None
    assert db.query(MovimientoInventario).count() == 0


def test_kardex_devuelve_los_movimientos_mas_recientes_primero(db, admin, crear_variante):
    variante = crear_variante(stock=0)
    servicio = ServicioInventario(db)

    servicio.registrar_entrada(variante=variante, cantidad=10, usuario_id=admin.id)
    servicio.registrar_salida(variante=variante, cantidad=2, usuario_id=admin.id)
    servicio.registrar_entrada(variante=variante, cantidad=5, usuario_id=admin.id)
    db.commit()

    kardex = servicio.kardex_variante(variante.id)

    assert len(kardex) == 3
    assert kardex[0].cantidad == 5
    # El stock final del kardex coincide con el de la variante.
    assert kardex[0].stock_nuevo == variante.stock == 13


def test_stock_critico_lista_las_variantes_bajo_umbral(db, crear_variante):
    crear_variante(sku="CRIT-001", stock=2, stock_minimo=5)
    en_umbral = crear_variante(sku="IGUAL-01", color="Blanco", stock=5, stock_minimo=5)
    crear_variante(sku="OK-001", color="Azul", stock=50, stock_minimo=5)

    criticas = ServicioInventario(db).listar_stock_critico()
    skus = {variante.sku for variante in criticas}

    assert "CRIT-001" in skus
    # El umbral es inclusivo: stock == minimo tambien es critico.
    assert en_umbral.sku in skus
    assert "OK-001" not in skus
