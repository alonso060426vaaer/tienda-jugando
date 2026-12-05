"""Routers de la API JSON."""

from app.routers.api import auth, catalogo, clientes, inventario, reportes, ventas

ROUTERS_API = [
    auth.router,
    catalogo.router,
    clientes.router,
    ventas.router,
    inventario.router,
    reportes.router,
]
