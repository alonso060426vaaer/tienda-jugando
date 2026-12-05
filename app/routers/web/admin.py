"""Vistas de administracion: categorias, productos y variantes.

Todas estas rutas exigen perfil de administrador. Los endpoints solo
recogen el formulario, arman el esquema y delegan en el servicio.
"""

from datetime import date, timedelta
from decimal import Decimal

from fastapi import APIRouter, File, Form, Request, UploadFile, status
from fastapi.responses import RedirectResponse

from app.dependencies import DB, SoloAdmin
from app.models.enums import Genero, Talla
from app.schemas.categoria import CategoriaActualizar, CategoriaCrear
from app.schemas.producto import ProductoActualizar, ProductoCrear
from app.schemas.reporte import FiltrosReporteVentas
from app.schemas.variante import VarianteActualizar, VarianteCrear
from app.services.servicio_categoria import ServicioCategoria
from app.services.servicio_producto import ServicioProducto
from app.services.servicio_reporte import ServicioReporte
from app.services.servicio_variante import ServicioVariante
from app.services.servicio_venta import ServicioVenta
from app.utils.flash import AVISO, EXITO, flash
from app.utils.plantillas import renderizar

router = APIRouter(prefix="/admin", tags=["Administracion"])


async def _leer_imagen(imagen: UploadFile | None) -> tuple[bytes | None, str | None]:
    """Lee el archivo subido. Devuelve (None, None) si no se envio ninguno."""
    if imagen is None or not imagen.filename:
        return None, None
    return await imagen.read(), imagen.filename


# ======================================================================
# Panel
# ======================================================================
@router.get("")
def panel(request: Request, db: DB, usuario: SoloAdmin):
    """Panel principal con los indicadores del negocio."""
    servicio = ServicioReporte(db)
    hoy = date.today()
    inicio = hoy - timedelta(days=13)

    # Ventas de las ultimas dos semanas, con los dias sin ventas en cero.
    por_dia = {
        fila.periodo[:10]: fila
        for fila in servicio.ventas_por_fecha(FiltrosReporteVentas(desde=inicio, hasta=hoy))
    }
    dias = []
    for numero in range(14):
        dia = inicio + timedelta(days=numero)
        fila = por_dia.get(dia.isoformat())
        dias.append(
            {
                "fecha": dia,
                "total": fila.total if fila else Decimal("0"),
                "ventas": fila.cantidad_ventas if fila else 0,
            }
        )

    return renderizar(
        request,
        "admin/panel.html",
        {
            "resumen": servicio.resumen_general(),
            "resumen_hoy": servicio.resumen_general(desde=hoy, hasta=hoy),
            "dias": dias,
            "maximo_dia": max((d["total"] for d in dias), default=Decimal("0")),
            "por_metodo": servicio.ventas_por_metodo_pago(desde=hoy - timedelta(days=29)),
            "stock_critico": servicio.stock_critico(limite=8),
            "mas_vendidos": servicio.productos_mas_vendidos(limite=5),
            "ventas_recientes": ServicioVenta(db).listar_recientes(6),
        },
    )


# ======================================================================
# Categorias
# ======================================================================
@router.get("/categorias")
def listar_categorias(request: Request, db: DB, usuario: SoloAdmin):
    return renderizar(
        request,
        "admin/categorias.html",
        {"categorias": ServicioCategoria(db).listar(solo_activas=False)},
    )


@router.post("/categorias")
def crear_categoria(
    request: Request,
    db: DB,
    usuario: SoloAdmin,
    nombre: str = Form(...),
    descripcion: str = Form(""),
):
    datos = CategoriaCrear(nombre=nombre, descripcion=descripcion.strip() or None)
    categoria = ServicioCategoria(db).crear(datos)

    flash(request, f"Categoría '{categoria.nombre}' creada.", EXITO)
    return RedirectResponse("/admin/categorias", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/categorias/{categoria_id}")
def actualizar_categoria(
    request: Request,
    db: DB,
    usuario: SoloAdmin,
    categoria_id: int,
    nombre: str = Form(...),
    descripcion: str = Form(""),
    activo: bool = Form(False),
):
    datos = CategoriaActualizar(
        nombre=nombre, descripcion=descripcion.strip() or None, activo=activo
    )
    categoria = ServicioCategoria(db).actualizar(categoria_id, datos)

    flash(request, f"Categoría '{categoria.nombre}' actualizada.", EXITO)
    return RedirectResponse("/admin/categorias", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/categorias/{categoria_id}/eliminar")
def eliminar_categoria(request: Request, db: DB, usuario: SoloAdmin, categoria_id: int):
    ServicioCategoria(db).eliminar(categoria_id)

    flash(request, "Categoría eliminada.", AVISO)
    return RedirectResponse("/admin/categorias", status_code=status.HTTP_303_SEE_OTHER)


# ======================================================================
# Productos
# ======================================================================
@router.get("/productos")
def listar_productos(request: Request, db: DB, usuario: SoloAdmin):
    return renderizar(
        request,
        "admin/productos.html",
        {
            "productos": ServicioProducto(db).listar(),
            "categorias": ServicioCategoria(db).listar(solo_activas=False),
        },
    )


@router.get("/productos/nuevo")
def formulario_producto_nuevo(request: Request, db: DB, usuario: SoloAdmin):
    return renderizar(
        request,
        "admin/producto_form.html",
        {
            "producto": None,
            "categorias": ServicioCategoria(db).listar(solo_activas=True),
        },
    )


@router.post("/productos/nuevo")
async def crear_producto(
    request: Request,
    db: DB,
    usuario: SoloAdmin,
    nombre: str = Form(...),
    categoria_id: int = Form(...),
    descripcion: str = Form(""),
    marca: str = Form(""),
    genero: Genero = Form(Genero.UNISEX),
    imagen: UploadFile | None = File(None),
):
    contenido, nombre_archivo = await _leer_imagen(imagen)

    datos = ProductoCrear(
        nombre=nombre,
        categoria_id=categoria_id,
        descripcion=descripcion.strip() or None,
        marca=marca.strip() or None,
        genero=genero,
    )
    producto = ServicioProducto(db).crear(
        datos, imagen_bytes=contenido, imagen_nombre=nombre_archivo
    )

    flash(request, f"Producto '{producto.nombre}' creado. Agregue sus variantes.", EXITO)
    return RedirectResponse(
        f"/admin/productos/{producto.id}/variantes", status_code=status.HTTP_303_SEE_OTHER
    )


@router.get("/productos/{producto_id}/editar")
def formulario_producto_editar(
    request: Request, db: DB, usuario: SoloAdmin, producto_id: int
):
    return renderizar(
        request,
        "admin/producto_form.html",
        {
            "producto": ServicioProducto(db).obtener(producto_id),
            "categorias": ServicioCategoria(db).listar(solo_activas=False),
        },
    )


@router.post("/productos/{producto_id}/editar")
async def actualizar_producto(
    request: Request,
    db: DB,
    usuario: SoloAdmin,
    producto_id: int,
    nombre: str = Form(...),
    categoria_id: int = Form(...),
    descripcion: str = Form(""),
    marca: str = Form(""),
    genero: Genero = Form(Genero.UNISEX),
    activo: bool = Form(False),
    imagen: UploadFile | None = File(None),
):
    contenido, nombre_archivo = await _leer_imagen(imagen)

    datos = ProductoActualizar(
        nombre=nombre,
        categoria_id=categoria_id,
        descripcion=descripcion.strip() or None,
        marca=marca.strip() or None,
        genero=genero,
        activo=activo,
    )
    producto = ServicioProducto(db).actualizar(
        producto_id, datos, imagen_bytes=contenido, imagen_nombre=nombre_archivo
    )

    flash(request, f"Producto '{producto.nombre}' actualizado.", EXITO)
    return RedirectResponse("/admin/productos", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/productos/{producto_id}/desactivar")
def desactivar_producto(request: Request, db: DB, usuario: SoloAdmin, producto_id: int):
    """Borrado logico: la via correcta para retirar un producto con historico."""
    producto = ServicioProducto(db).desactivar(producto_id)

    flash(request, f"Producto '{producto.nombre}' desactivado.", AVISO)
    return RedirectResponse("/admin/productos", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/productos/{producto_id}/reactivar")
def reactivar_producto(request: Request, db: DB, usuario: SoloAdmin, producto_id: int):
    producto = ServicioProducto(db).reactivar(producto_id)

    flash(request, f"Producto '{producto.nombre}' reactivado.", EXITO)
    return RedirectResponse("/admin/productos", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/productos/{producto_id}/eliminar")
def eliminar_producto(request: Request, db: DB, usuario: SoloAdmin, producto_id: int):
    """Solo prospera si el producto nunca se vendio; si no, lo desactiva."""
    ServicioProducto(db).eliminar(producto_id)

    flash(request, "Producto eliminado definitivamente.", AVISO)
    return RedirectResponse("/admin/productos", status_code=status.HTTP_303_SEE_OTHER)


# ======================================================================
# Variantes
# ======================================================================
@router.get("/productos/{producto_id}/variantes")
def listar_variantes(request: Request, db: DB, usuario: SoloAdmin, producto_id: int):
    """Variantes de un producto, con su stock y su kardex al alcance."""
    return renderizar(
        request,
        "admin/variantes.html",
        {
            "producto": ServicioProducto(db).obtener(producto_id),
            "variantes": ServicioVariante(db).listar_por_producto(producto_id),
        },
    )


@router.post("/productos/{producto_id}/variantes")
def crear_variante(
    request: Request,
    db: DB,
    usuario: SoloAdmin,
    producto_id: int,
    talla: Talla = Form(...),
    color: str = Form(...),
    precio: Decimal = Form(...),
    stock_inicial: int = Form(0),
    stock_minimo: int = Form(5),
    sku: str = Form(""),
):
    datos = VarianteCrear(
        producto_id=producto_id,
        talla=talla,
        color=color,
        precio=precio,
        stock_inicial=stock_inicial,
        stock_minimo=stock_minimo,
        sku=sku.strip() or None,
    )
    variante = ServicioVariante(db).crear(datos, usuario)

    flash(request, f"Variante {variante.sku} creada.", EXITO)
    return RedirectResponse(
        f"/admin/productos/{producto_id}/variantes", status_code=status.HTTP_303_SEE_OTHER
    )


@router.post("/variantes/{variante_id}")
def actualizar_variante(
    request: Request,
    db: DB,
    usuario: SoloAdmin,
    variante_id: int,
    talla: Talla = Form(...),
    color: str = Form(...),
    precio: Decimal = Form(...),
    stock_minimo: int = Form(5),
    activo: bool = Form(False),
):
    """El stock no se toca aqui: se mueve desde la seccion de inventario."""
    datos = VarianteActualizar(
        talla=talla, color=color, precio=precio, stock_minimo=stock_minimo, activo=activo
    )
    variante = ServicioVariante(db).actualizar(variante_id, datos)

    flash(request, f"Variante {variante.sku} actualizada.", EXITO)
    return RedirectResponse(
        f"/admin/productos/{variante.producto_id}/variantes",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/variantes/{variante_id}/eliminar")
def eliminar_variante(request: Request, db: DB, usuario: SoloAdmin, variante_id: int):
    servicio = ServicioVariante(db)
    producto_id = servicio.obtener(variante_id).producto_id
    servicio.eliminar(variante_id)

    flash(request, "Variante eliminada.", AVISO)
    return RedirectResponse(
        f"/admin/productos/{producto_id}/variantes", status_code=status.HTTP_303_SEE_OTHER
    )
