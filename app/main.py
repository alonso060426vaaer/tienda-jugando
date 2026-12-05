"""Punto de entrada de la aplicacion FastAPI."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.config import DIRECTORIO_RAIZ, config
from app.error_handlers import registrar_manejadores
from app.middleware import ContextoUsuarioMiddleware, FiltrosVaciosMiddleware
from app.routers import TODOS_LOS_ROUTERS

logging.basicConfig(
    level=logging.DEBUG if config.debug else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("tienda")


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    """Arranque y apagado de la aplicacion."""
    config.ruta_uploads.mkdir(parents=True, exist_ok=True)

    if config.es_produccion and config.secret_key.startswith("cambiar"):
        raise RuntimeError(
            "SECRET_KEY sigue con el valor de ejemplo. Cambiela antes de desplegar."
        )

    logger.info("%s iniciado en modo %s", config.app_name, config.app_env)
    yield
    logger.info("%s detenido", config.app_name)


def crear_app() -> FastAPI:
    """Fabrica de la aplicacion: facilita las pruebas y el despliegue."""
    app = FastAPI(
        title=config.app_name,
        description="Sistema de catalogo y ventas de ropa por talla y color.",
        version="1.0.0",
        lifespan=ciclo_de_vida,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # --- Middleware (el ultimo registrado es el primero en ejecutarse) ---
    app.add_middleware(ContextoUsuarioMiddleware)
    app.add_middleware(
        SessionMiddleware,
        secret_key=config.secret_key,
        # Nombre propio: en localhost otros sistemas usan la cookie "session".
        session_cookie="tienda_sesion",
        max_age=config.session_max_age,
        same_site="lax",
        https_only=config.es_produccion,
    )
    app.add_middleware(FiltrosVaciosMiddleware)

    # --- Archivos estaticos ---
    app.mount(
        "/static",
        StaticFiles(directory=str(DIRECTORIO_RAIZ / "app" / "static")),
        name="static",
    )

    # --- Manejo centralizado de errores ---
    registrar_manejadores(app)

    # --- Rutas ---
    for router in TODOS_LOS_ROUTERS:
        app.include_router(router)

    @app.get("/salud", tags=["Sistema"])
    def estado_salud():
        """Comprobacion rapida de que el servicio esta vivo."""
        return {"estado": "ok", "app": config.app_name, "entorno": config.app_env}

    return app


app = crear_app()
