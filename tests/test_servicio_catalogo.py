"""Pruebas del catalogo: busqueda, filtros y paginacion."""

from decimal import Decimal

from app.models.enums import Talla
from app.schemas.producto import FiltrosCatalogo
from app.services.servicio_catalogo import ServicioCatalogo


def _preparar(crear_variante):
    """Tres variantes del mismo producto, con precios y tallas distintas."""
    crear_variante(sku="CAT-S-NEG", talla=Talla.S, color="Negro", precio="40.00", stock=5)
    crear_variante(sku="CAT-M-BLA", talla=Talla.M, color="Blanco", precio="60.00", stock=0)
    crear_variante(sku="CAT-L-AZU", talla=Talla.L, color="Azul", precio="90.00", stock=3)


def test_busqueda_sin_filtros_devuelve_el_producto(db, crear_variante):
    _preparar(crear_variante)

    resultado = ServicioCatalogo(db).buscar(FiltrosCatalogo())

    assert resultado.paginacion.total == 1
    ficha = resultado.fichas[0]
    assert ficha.precio_minimo == Decimal("40.00")
    assert ficha.precio_maximo == Decimal("90.00")
    assert ficha.stock_total == 8


def test_filtro_por_talla_ajusta_los_precios_mostrados(db, crear_variante):
    """El precio de la ficha refleja solo las variantes que pasan el filtro."""
    _preparar(crear_variante)

    resultado = ServicioCatalogo(db).buscar(FiltrosCatalogo(talla=Talla.L))

    assert resultado.paginacion.total == 1
    assert resultado.fichas[0].precio_minimo == Decimal("90.00")


def test_filtro_por_talla_sin_coincidencias(db, crear_variante):
    _preparar(crear_variante)

    resultado = ServicioCatalogo(db).buscar(FiltrosCatalogo(talla=Talla.XXL))

    assert resultado.paginacion.total == 0
    assert resultado.fichas == []


def test_filtro_por_rango_de_precio(db, crear_variante):
    _preparar(crear_variante)
    servicio = ServicioCatalogo(db)

    dentro = servicio.buscar(
        FiltrosCatalogo(precio_min=Decimal("50.00"), precio_max=Decimal("70.00"))
    )
    fuera = servicio.buscar(FiltrosCatalogo(precio_min=Decimal("500.00")))

    assert dentro.paginacion.total == 1
    assert dentro.fichas[0].precio_minimo == Decimal("60.00")
    assert fuera.paginacion.total == 0


def test_filtro_por_color(db, crear_variante):
    _preparar(crear_variante)

    resultado = ServicioCatalogo(db).buscar(FiltrosCatalogo(color="Azul"))

    assert resultado.paginacion.total == 1
    assert resultado.fichas[0].precio_minimo == Decimal("90.00")


def test_filtro_solo_con_stock_excluye_lo_agotado(db, crear_variante):
    _preparar(crear_variante)

    resultado = ServicioCatalogo(db).buscar(
        FiltrosCatalogo(talla=Talla.M, solo_con_stock=True)
    )

    # La talla M existe pero esta agotada.
    assert resultado.paginacion.total == 0


def test_busqueda_por_texto_y_por_sku(db, crear_variante):
    _preparar(crear_variante)
    servicio = ServicioCatalogo(db)

    por_nombre = servicio.buscar(FiltrosCatalogo(busqueda="polo"))
    por_marca = servicio.buscar(FiltrosCatalogo(busqueda="andes"))
    por_sku = servicio.buscar(FiltrosCatalogo(busqueda="CAT-L-AZU"))
    sin_resultado = servicio.buscar(FiltrosCatalogo(busqueda="zapatilla"))

    assert por_nombre.paginacion.total == 1
    assert por_marca.paginacion.total == 1
    assert por_sku.paginacion.total == 1
    assert sin_resultado.paginacion.total == 0


def test_producto_inactivo_no_aparece_en_el_catalogo(db, producto, crear_variante):
    _preparar(crear_variante)

    producto.activo = False
    db.commit()

    resultado = ServicioCatalogo(db).buscar(FiltrosCatalogo())
    assert resultado.paginacion.total == 0


def test_paginacion_calcula_bien_los_metadatos(db, crear_variante):
    _preparar(crear_variante)

    resultado = ServicioCatalogo(db).buscar(FiltrosCatalogo(pagina=1, tamano=1))

    assert resultado.paginacion.total == 1
    assert resultado.paginacion.total_paginas == 1
    assert not resultado.paginacion.hay_siguiente
    assert not resultado.paginacion.hay_anterior
