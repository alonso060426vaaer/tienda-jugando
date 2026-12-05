"""Registro central de modelos.

Importar este paquete deja todas las tablas cargadas en Base.metadata,
que es lo que necesitan Alembic, crear_tablas() y las pruebas.
"""

from app.models.base import Base, TimestampMixin
from app.models.carrito import Carrito, ItemCarrito
from app.models.categoria import Categoria
from app.models.cliente import Cliente
from app.models.devolucion import DetalleDevolucion, Devolucion
from app.models.enums import (
    EstadoCarrito,
    EstadoVenta,
    Genero,
    MetodoPago,
    RolUsuario,
    Talla,
    TipoDocumento,
    TipoMovimiento,
    TipoReferencia,
)
from app.models.movimiento_inventario import MovimientoInventario
from app.models.producto import Producto
from app.models.usuario import Usuario
from app.models.variante import Variante
from app.models.venta import DetalleVenta, Venta

__all__ = [
    "Base",
    "TimestampMixin",
    "Usuario",
    "Categoria",
    "Producto",
    "Variante",
    "Cliente",
    "Venta",
    "DetalleVenta",
    "Devolucion",
    "DetalleDevolucion",
    "MovimientoInventario",
    "Carrito",
    "ItemCarrito",
    "RolUsuario",
    "Genero",
    "Talla",
    "TipoDocumento",
    "MetodoPago",
    "EstadoVenta",
    "TipoMovimiento",
    "TipoReferencia",
    "EstadoCarrito",
]
