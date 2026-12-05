"""Routers de las vistas HTML."""

from app.routers.web import (
    admin,
    auth,
    carrito,
    catalogo,
    clientes,
    devoluciones,
    inventario,
    reportes,
    ventas,
)

ROUTERS_WEB = [
    auth.router,
    catalogo.router,
    carrito.router,
    ventas.router,
    devoluciones.router,
    clientes.router,
    inventario.router,
    reportes.router,
    admin.router,
]
