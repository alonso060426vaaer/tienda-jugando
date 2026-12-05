"""Pruebas de la aritmetica monetaria: IGV y reparto de descuentos."""

from decimal import Decimal

import pytest

from app.utils.dinero import desglosar_igv, redondear, repartir_descuento

TASA = Decimal("0.18")


@pytest.mark.parametrize(
    "total,base_esperada,igv_esperado",
    [
        ("118.00", "100.00", "18.00"),
        ("59.00", "50.00", "9.00"),
        ("49.90", "42.29", "7.61"),
        ("0.00", "0.00", "0.00"),
        ("1.00", "0.85", "0.15"),
    ],
)
def test_desglose_de_igv(total, base_esperada, igv_esperado):
    base, igv = desglosar_igv(Decimal(total), TASA)

    assert base == Decimal(base_esperada)
    assert igv == Decimal(igv_esperado)


@pytest.mark.parametrize(
    "total", ["0.01", "0.99", "13.37", "99.99", "1234.56", "7777.77"]
)
def test_base_mas_igv_siempre_reconstruye_el_total(total):
    """Invariante del sistema: nunca hay descuadre de centimos."""
    total_decimal = Decimal(total)
    base, igv = desglosar_igv(total_decimal, TASA)

    assert base + igv == total_decimal


def test_tasa_cero_no_genera_igv():
    base, igv = desglosar_igv(Decimal("100.00"), Decimal("0"))

    assert base == Decimal("100.00")
    assert igv == Decimal("0.00")


def test_reparto_proporcional_del_descuento():
    importes = [Decimal("100.00"), Decimal("300.00")]
    repartos = repartir_descuento(Decimal("40.00"), importes)

    assert repartos == [Decimal("10.00"), Decimal("30.00")]
    assert sum(repartos) == Decimal("40.00")


def test_el_reparto_siempre_suma_el_descuento_exacto():
    """La ultima linea absorbe el residuo del redondeo."""
    importes = [Decimal("33.33"), Decimal("33.33"), Decimal("33.34")]
    repartos = repartir_descuento(Decimal("10.00"), importes)

    assert sum(repartos) == Decimal("10.00")
    assert len(repartos) == 3


def test_descuento_cero_no_reparte_nada():
    repartos = repartir_descuento(Decimal("0.00"), [Decimal("50.00"), Decimal("50.00")])

    assert repartos == [Decimal("0.00"), Decimal("0.00")]


def test_redondeo_comercial_medio_hacia_arriba():
    assert redondear("10.005") == Decimal("10.01")
    assert redondear("10.004") == Decimal("10.00")
    assert redondear(7) == Decimal("7.00")
