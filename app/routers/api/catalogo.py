"""API del catalogo: categorias, productos y variantes (JSON)."""

from decimal import Decimal

from fastapi import APIRouter, Query, status

from app.dependencies import DB, SoloAdmin
from app.models.enums import Genero, Talla
from app.schemas.categoria import CategoriaActualizar, CategoriaCrear, CategoriaLeer
from app.schemas.common import Pagina, RespuestaMensaje
from app.schemas.producto import (
    FiltrosCatalogo,
    ProductoActualizar,
    ProductoCatalogo,
    ProductoCrear,
    ProductoDetalle,
    ProductoLeer,
)
from app.schemas.variante import VarianteActualizar, VarianteCrear, VarianteLeer
from app.services.servicio_catalogo import ServicioCatalogo
from app.services.servicio_categoria import ServicioCategoria
from app.services.servicio_producto import ServicioProducto
from app.services.servicio_variante import ServicioVariante

router = APIRouter(prefix="/api", tags=["API - Catalogo"])


# ======================================================================
# Categorias
# ======================================================================
@router.get("/categorias", response_model=list[CategoriaLeer])
def listar_categorias(db: DB, solo_activas: bool = True):
    return ServicioCategoria(db).listar(solo_activas=solo_activas)


@router.post(
    "/categorias", response_model=CategoriaLeer, status_code=status.HTTP_201_CREATED
)
def crear_categoria(db: DB, usuario: SoloAdmin, datos: CategoriaCrear):
    return ServicioCategoria(db).crear(datos)


@router.get("/categorias/{categoria_id}", response_model=CategoriaLeer)
def obtener_categoria(db: DB, categoria_id: int):
    return ServicioCategoria(db).obtener(categoria_id)


@router.patch("/categorias/{categoria_id}", response_model=CategoriaLeer)
def actualizar_categoria(
    db: DB, usuario: SoloAdmin, categoria_id: int, datos: CategoriaActualizar
):
    return ServicioCategoria(db).actualizar(categoria_id, datos)


@router.delete("/categorias/{categoria_id}", response_model=RespuestaMensaje)
def eliminar_categoria(db: DB, usuario: SoloAdmin, categoria_id: int):
    ServicioCategoria(db).eliminar(categoria_id)
    return RespuestaMensaje(mensaje="Categoría eliminada.")


# ======================================================================
# Catalogo (busqueda con filtros y paginacion)
# ======================================================================
@router.get("/catalogo", response_model=Pagina[ProductoCatalogo])
def buscar_catalogo(
    db: DB,
    q: str | None = None,
    categoria_id: int | None = None,
    talla: Talla | None = None,
    color: str | None = None,
    genero: Genero | None = None,
    precio_min: Decimal | None = None,
    precio_max: Decimal | None = None,
    solo_con_stock: bool = False,
    orden: str = "relevancia",
    pagina: int = Query(default=1, ge=1),
    tamano: int = Query(default=12, ge=1, le=100),
):
    """Busqueda del catalogo con todos los filtros combinables."""
    filtros = FiltrosCatalogo(
        busqueda=q,
        categoria_id=categoria_id,
        talla=talla,
        color=color,
        genero=genero,
        precio_min=precio_min,
        precio_max=precio_max,
        solo_con_stock=solo_con_stock,
        orden=orden,
        pagina=pagina,
        tamano=tamano,
    )
    resultado = ServicioCatalogo(db).buscar(filtros)

    items = [
        ProductoCatalogo(
            id=ficha.producto.id,
            nombre=ficha.producto.nombre,
            slug=ficha.producto.slug,
            marca=ficha.producto.marca,
            genero=ficha.producto.genero,
            imagen=ficha.producto.imagen,
            categoria=ficha.producto.categoria,
            precio_minimo=ficha.precio_minimo,
            precio_maximo=ficha.precio_maximo,
            stock_total=ficha.stock_total,
        )
        for ficha in resultado.fichas
    ]

    return Pagina.construir(
        items=items,
        total=resultado.paginacion.total,
        pagina=filtros.pagina,
        tamano=filtros.tamano,
    )


# ======================================================================
# Productos
# ======================================================================
@router.get("/productos", response_model=list[ProductoLeer])
def listar_productos(db: DB, solo_activos: bool = False):
    return ServicioProducto(db).listar(solo_activos=solo_activos)


@router.post("/productos", response_model=ProductoLeer, status_code=status.HTTP_201_CREATED)
def crear_producto(db: DB, usuario: SoloAdmin, datos: ProductoCrear):
    """Alta sin imagen. La carga de imagen se hace desde el panel web."""
    return ServicioProducto(db).crear(datos)


@router.get("/productos/{producto_id}", response_model=ProductoDetalle)
def obtener_producto(db: DB, producto_id: int):
    return ServicioProducto(db).obtener(producto_id)


@router.patch("/productos/{producto_id}", response_model=ProductoLeer)
def actualizar_producto(
    db: DB, usuario: SoloAdmin, producto_id: int, datos: ProductoActualizar
):
    return ServicioProducto(db).actualizar(producto_id, datos)


@router.delete("/productos/{producto_id}", response_model=RespuestaMensaje)
def eliminar_producto(db: DB, usuario: SoloAdmin, producto_id: int):
    """Responde 422 si el producto tiene ventas; en ese caso queda desactivado."""
    ServicioProducto(db).eliminar(producto_id)
    return RespuestaMensaje(mensaje="Producto eliminado.")


# ======================================================================
# Variantes
# ======================================================================
@router.get("/productos/{producto_id}/variantes", response_model=list[VarianteLeer])
def listar_variantes(db: DB, producto_id: int):
    return ServicioVariante(db).listar_por_producto(producto_id)


@router.post("/variantes", response_model=VarianteLeer, status_code=status.HTTP_201_CREATED)
def crear_variante(db: DB, usuario: SoloAdmin, datos: VarianteCrear):
    return ServicioVariante(db).crear(datos, usuario)


@router.get("/variantes/buscar", response_model=list[VarianteLeer])
def buscar_variantes(
    db: DB, q: str, limite: int = Query(default=20, ge=1, le=50)
):
    """Busqueda rapida por SKU o nombre, pensada para el punto de venta."""
    return ServicioVariante(db).buscar(q, limite)


@router.get("/variantes/{variante_id}", response_model=VarianteLeer)
def obtener_variante(db: DB, variante_id: int):
    return ServicioVariante(db).obtener(variante_id)


@router.patch("/variantes/{variante_id}", response_model=VarianteLeer)
def actualizar_variante(
    db: DB, usuario: SoloAdmin, variante_id: int, datos: VarianteActualizar
):
    return ServicioVariante(db).actualizar(variante_id, datos)


@router.delete("/variantes/{variante_id}", response_model=RespuestaMensaje)
def eliminar_variante(db: DB, usuario: SoloAdmin, variante_id: int):
    ServicioVariante(db).eliminar(variante_id)
    return RespuestaMensaje(mensaje="Variante eliminada.")
