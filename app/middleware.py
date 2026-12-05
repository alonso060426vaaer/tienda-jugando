"""Middleware propio de la aplicacion."""

from urllib.parse import parse_qsl, urlencode

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.database import SesionLocal
from app.repositories.repo_carrito import RepositorioCarrito
from app.security import obtener_usuario_id_de_sesion
from app.services.servicio_auth import ServicioAuth

# Rutas para las que no vale la pena consultar la base de datos.
PREFIJOS_IGNORADOS = ("/static", "/favicon.ico", "/docs", "/redoc", "/openapi.json")


class FiltrosVaciosMiddleware:
    """Descarta los parametros vacios de las peticiones GET.

    Un filtro en "Todas" viaja como `categoria_id=`; FastAPI no puede convertir
    "" a numero, fecha o enum y respondia con error de validacion. Vacio es lo
    mismo que no filtrar.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope.get("method") == "GET" and scope.get("query_string"):
            pares = parse_qsl(scope["query_string"].decode("latin-1"), keep_blank_values=True)
            limpios = [(clave, valor) for clave, valor in pares if valor.strip() != ""]
            if len(limpios) != len(pares):
                scope = dict(scope)
                scope["query_string"] = urlencode(limpios).encode("latin-1")
        await self.app(scope, receive, send)


class ContextoUsuarioMiddleware(BaseHTTPMiddleware):
    """Deja el usuario y el contador del carrito en request.state.

    Asi la barra de navegacion los tiene siempre disponibles sin que cada
    vista tenga que pasarlos a mano.
    """

    async def dispatch(self, request: Request, call_next):
        request.state.usuario = None
        request.state.usuario_resuelto = False
        request.state.items_carrito = 0

        if request.url.path.startswith(PREFIJOS_IGNORADOS):
            return await call_next(request)

        usuario_id = obtener_usuario_id_de_sesion(request)

        if usuario_id is not None:
            db = SesionLocal()
            try:
                usuario = ServicioAuth(db).obtener_usuario_sesion(usuario_id)
                request.state.usuario = usuario
                request.state.usuario_resuelto = True

                if usuario is not None:
                    request.state.items_carrito = RepositorioCarrito(db).contar_articulos(
                        usuario.id
                    )
            finally:
                db.close()

        return await call_next(request)
