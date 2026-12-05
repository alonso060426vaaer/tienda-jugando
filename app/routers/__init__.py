"""Registro de todos los routers de la aplicacion."""

from app.routers.api import ROUTERS_API
from app.routers.web import ROUTERS_WEB

TODOS_LOS_ROUTERS = [*ROUTERS_API, *ROUTERS_WEB]

__all__ = ["ROUTERS_API", "ROUTERS_WEB", "TODOS_LOS_ROUTERS"]
