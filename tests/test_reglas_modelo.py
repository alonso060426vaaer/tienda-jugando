"""Pruebas de las reglas duras aplicadas en la propia base de datos."""

from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.enums import Talla
from app.models.variante import Variante


def test_el_sku_es_unico(db, producto, crear_variante):
    crear_variante(sku="UNICO-001")

    db.add(
        Variante(
            producto_id=producto.id,
            talla=Talla.L,
            color="Blanco",
            sku="UNICO-001",
            stock=5,
            precio=Decimal("50.00"),
        )
    )

    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_el_precio_debe_ser_mayor_que_cero(db, producto):
    db.add(
        Variante(
            producto_id=producto.id,
            talla=Talla.M,
            color="Negro",
            sku="PRECIO-CERO",
            stock=5,
            precio=Decimal("0.00"),
        )
    )

    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_el_stock_no_puede_ser_negativo(db, producto):
    db.add(
        Variante(
            producto_id=producto.id,
            talla=Talla.M,
            color="Negro",
            sku="STOCK-NEG",
            stock=-1,
            precio=Decimal("50.00"),
        )
    )

    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_no_se_repite_talla_y_color_en_un_producto(db, producto, crear_variante):
    crear_variante(sku="COMBO-001", talla=Talla.M, color="Negro")

    db.add(
        Variante(
            producto_id=producto.id,
            talla=Talla.M,
            color="Negro",
            sku="COMBO-002",
            stock=5,
            precio=Decimal("60.00"),
        )
    )

    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_propiedades_de_stock_de_la_variante(crear_variante):
    critica = crear_variante(sku="CRIT-01", stock=3, stock_minimo=5)
    agotada = crear_variante(sku="AGOT-01", color="Blanco", stock=0)
    sana = crear_variante(sku="SANA-01", color="Azul", stock=50, stock_minimo=5)

    assert critica.stock_critico and critica.hay_stock
    assert agotada.stock_critico and not agotada.hay_stock
    assert not sana.stock_critico
    assert sana.tiene_stock_para(50)
    assert not sana.tiene_stock_para(51)
