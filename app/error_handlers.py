"""Manejo centralizado de errores.

Un unico lugar decide como se traduce cada excepcion a respuesta HTTP.
Las rutas /api responden JSON; las vistas web responden HTML o redirigen
al login segun corresponda. Ningun endpoint captura excepciones.
"""

import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse, Response
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.exceptions import ErrorDominio, NoAutenticadoError
from app.utils.flash import ERROR, flash
from app.utils.plantillas import renderizar

logger = logging.getLogger("tienda")

PLANTILLAS_ERROR = {
    403: "errors/403.html",
    404: "errors/404.html",
}


def _es_peticion_api(request: Request) -> bool:
    """Distingue una llamada a la API de una navegacion del navegador."""
    if request.url.path.startswith("/api"):
        return True
    return "application/json" in request.headers.get("accept", "")


def _respuesta_json(codigo: str, mensaje: str, detalles: dict, status_code: int) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"codigo": codigo, "mensaje": mensaje, "detalles": detalles},
    )


def _respuesta_html(
    request: Request, codigo: str, mensaje: str, status_code: int
) -> Response:
    """Para las vistas: pagina de error dedicada o vuelta atras con aviso."""
    plantilla = PLANTILLAS_ERROR.get(status_code)

    if plantilla:
        return renderizar(
            request,
            plantilla,
            {"codigo": codigo, "mensaje": mensaje},
            status_code=status_code,
        )

    # Errores de negocio: se avisa y se devuelve al usuario a donde estaba.
    flash(request, mensaje, ERROR)
    destino = request.headers.get("referer") or "/"
    return RedirectResponse(destino, status_code=status.HTTP_303_SEE_OTHER)


def registrar_manejadores(app: FastAPI) -> None:
    """Engancha todos los manejadores a la aplicacion."""

    @app.exception_handler(NoAutenticadoError)
    async def _sin_sesion(request: Request, exc: NoAutenticadoError):
        """Sin sesion: la API responde 401 y la web manda al login."""
        if _es_peticion_api(request):
            return _respuesta_json(exc.codigo, exc.mensaje, exc.detalles, exc.status_code)

        flash(request, exc.mensaje, ERROR)
        destino = f"/login?siguiente={request.url.path}"
        return RedirectResponse(destino, status_code=status.HTTP_303_SEE_OTHER)

    @app.exception_handler(ErrorDominio)
    async def _error_dominio(request: Request, exc: ErrorDominio):
        """Cualquier excepcion propia del dominio."""
        logger.info("Error de dominio [%s]: %s", exc.codigo, exc.mensaje)

        if _es_peticion_api(request):
            return _respuesta_json(exc.codigo, exc.mensaje, exc.detalles, exc.status_code)
        return _respuesta_html(request, exc.codigo, exc.mensaje, exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def _error_validacion(request: Request, exc: RequestValidationError):
        """Datos mal formados en el formulario o en el cuerpo JSON."""
        detalles = {
            ".".join(str(parte) for parte in error["loc"][1:]): error["msg"]
            for error in exc.errors()
        }
        mensaje = "Los datos enviados no son validos."

        if _es_peticion_api(request):
            return _respuesta_json("validacion", mensaje, detalles, 422)

        legible = "; ".join(f"{campo}: {texto}" for campo, texto in detalles.items())
        return _respuesta_html(request, "validacion", f"{mensaje} {legible}", 422)

    @app.exception_handler(IntegrityError)
    async def _error_integridad(request: Request, exc: IntegrityError):
        """Violacion de una restriccion de la base de datos."""
        logger.warning("Violacion de integridad: %s", exc.orig)
        mensaje = (
            "La operacion viola una restriccion de la base de datos "
            "(valor duplicado o dato relacionado inexistente)."
        )

        if _es_peticion_api(request):
            return _respuesta_json("integridad", mensaje, {}, 409)
        return _respuesta_html(request, "integridad", mensaje, 409)

    @app.exception_handler(SQLAlchemyError)
    async def _error_base_datos(request: Request, exc: SQLAlchemyError):
        logger.exception("Error de base de datos", exc_info=exc)
        mensaje = "Ocurrio un error al acceder a la base de datos."

        if _es_peticion_api(request):
            return _respuesta_json("error_bd", mensaje, {}, 500)
        return renderizar(request, "errors/500.html", {"mensaje": mensaje}, status_code=500)

    @app.exception_handler(StarletteHTTPException)
    async def _error_http(request: Request, exc: StarletteHTTPException):
        """404 y demas errores HTTP que no vienen del dominio."""
        mensaje = str(exc.detail) if exc.detail else "No se encontro la pagina solicitada."

        if _es_peticion_api(request):
            return _respuesta_json("http_error", mensaje, {}, exc.status_code)

        plantilla = PLANTILLAS_ERROR.get(exc.status_code)
        if plantilla:
            return renderizar(
                request, plantilla, {"mensaje": mensaje}, status_code=exc.status_code
            )
        return renderizar(request, "errors/500.html", {"mensaje": mensaje}, status_code=exc.status_code)

    @app.exception_handler(Exception)
    async def _error_no_controlado(request: Request, exc: Exception):
        """Ultima red de seguridad: nada llega crudo al usuario."""
        logger.exception("Error no controlado", exc_info=exc)
        mensaje = "Ocurrio un error inesperado. El incidente quedo registrado."

        if _es_peticion_api(request):
            return _respuesta_json("error_interno", mensaje, {}, 500)
        return renderizar(request, "errors/500.html", {"mensaje": mensaje}, status_code=500)
