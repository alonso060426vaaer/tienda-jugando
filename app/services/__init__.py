"""Punto unico de importacion de los servicios."""

from app.services.servicio_auth import ServicioAuth
from app.services.servicio_carrito import ServicioCarrito
from app.services.servicio_catalogo import ServicioCatalogo
from app.services.servicio_categoria import ServicioCategoria
from app.services.servicio_cliente import ServicioCliente
from app.services.servicio_devolucion import ServicioDevolucion
from app.services.servicio_inventario import ServicioInventario
from app.services.servicio_producto import ServicioProducto
from app.services.servicio_reporte import ServicioReporte
from app.services.servicio_variante import ServicioVariante
from app.services.servicio_venta import ServicioVenta

__all__ = [
    "ServicioAuth",
    "ServicioCategoria",
    "ServicioProducto",
    "ServicioVariante",
    "ServicioCatalogo",
    "ServicioCliente",
    "ServicioCarrito",
    "ServicioVenta",
    "ServicioDevolucion",
    "ServicioInventario",
    "ServicioReporte",
]
