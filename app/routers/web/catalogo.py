"""Vistas del catalogo publico: listado con filtros y ficha de producto."""

from decimal import Decimal

from fastapi import APIRouter, Query, Request

from app.config import config
from app.dependencies import DB
from app.exceptions import RecursoNoEncontradoError
from app.models.enums import Genero, Talla
from app.schemas.producto import FiltrosCatalogo
from app.services.servicio_catalogo import ServicioCatalogo
from app.utils.plantillas import renderizar

router = APIRouter(tags=["Catalogo"])


@router.get("/")
def inicio(request: Request, db: DB):
    """Portada: novedades del catalogo."""
    filtros = FiltrosCatalogo(orden="reciente", tamano=8, solo_con_stock=True)
    resultado = ServicioCatalogo(db).buscar(filtros)

    return renderizar(
        request,
        "catalogo/inicio.html",
        {"resultado": resultado, "filtros": filtros},
    )


@router.get("/catalogo")
def listar_catalogo(
    request: Request,
    db: DB,
    busqueda: str | None = Query(default=None, alias="q"),
    categoria_id: int | None = None,
    talla: Talla | None = None,
    color: str | None = None,
    genero: Genero | None = None,
    precio_min: Decimal | None = None,
    precio_max: Decimal | None = None,
    solo_con_stock: bool = False,
    orden: str = "relevancia",
    pagina: int = Query(default=1, ge=1),
):
    """Catalogo con busqueda, filtros combinables y paginacion."""
    filtros = FiltrosCatalogo(
        busqueda=busqueda,
        categoria_id=categoria_id,
        talla=talla,
        color=color,
        genero=genero,
        precio_min=precio_min,
        precio_max=precio_max,
        solo_con_stock=solo_con_stock,
        orden=orden,
        pagina=pagina,
        tamano=config.items_por_pagina,
    )
    resultado = ServicioCatalogo(db).buscar(filtros)

    return renderizar(
        request,
        "catalogo/lista.html",
        {
            "resultado": resultado,
            "filtros": filtros,
            "query_filtros": filtros.sin_paginacion(),
        },
    )


@router.get("/producto/{slug}")
def ver_producto(request: Request, db: DB, slug: str):
    """Ficha de producto con todas sus variantes."""
    servicio = ServicioCatalogo(db)
    producto = servicio.obtener_detalle(slug)

    if producto is None or not producto.activo:
        raise RecursoNoEncontradoError("Producto", slug)

    return renderizar(
        request,
        "catalogo/detalle.html",
        {
            "producto": producto,
            "variantes": producto.variantes_activas,
            "relacionados": servicio.relacionados(producto),
        },
    )
