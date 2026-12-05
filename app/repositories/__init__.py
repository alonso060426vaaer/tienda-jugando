"""Punto unico de importacion de los repositorios."""

from app.repositories.base import RepositorioBase
from app.repositories.repo_carrito import RepositorioCarrito
from app.repositories.repo_categoria import RepositorioCategoria
from app.repositories.repo_cliente import RepositorioCliente
from app.repositories.repo_devolucion import RepositorioDevolucion
from app.repositories.repo_inventario import RepositorioInventario
from app.repositories.repo_producto import RepositorioProducto
from app.repositories.repo_reporte import RepositorioReporte
from app.repositories.repo_usuario import RepositorioUsuario
from app.repositories.repo_variante import RepositorioVariante
from app.repositories.repo_venta import RepositorioVenta

__all__ = [
    "RepositorioBase",
    "RepositorioUsuario",
    "RepositorioCategoria",
    "RepositorioProducto",
    "RepositorioVariante",
    "RepositorioCliente",
    "RepositorioCarrito",
    "RepositorioVenta",
    "RepositorioDevolucion",
    "RepositorioInventario",
    "RepositorioReporte",
]
