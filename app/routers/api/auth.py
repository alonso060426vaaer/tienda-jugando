"""API de autenticacion (JSON)."""

from fastapi import APIRouter, Request

from app.dependencies import DB, UsuarioActual
from app.schemas.auth import CambioPassword, SolicitudLogin, UsuarioSesion
from app.schemas.common import RespuestaMensaje
from app.security import cerrar_sesion, iniciar_sesion
from app.services.servicio_auth import ServicioAuth

router = APIRouter(prefix="/api/auth", tags=["API - Autenticacion"])


@router.post("/login", response_model=UsuarioSesion)
def login(request: Request, db: DB, credenciales: SolicitudLogin):
    """Abre sesion y devuelve los datos del usuario."""
    usuario = ServicioAuth(db).autenticar(credenciales)
    iniciar_sesion(request, usuario.id)
    return usuario


@router.post("/logout", response_model=RespuestaMensaje)
def logout(request: Request):
    cerrar_sesion(request)
    return RespuestaMensaje(mensaje="Sesión cerrada correctamente.")


@router.get("/yo", response_model=UsuarioSesion)
def usuario_actual(usuario: UsuarioActual):
    """Datos del usuario de la sesion en curso."""
    return usuario


@router.post("/password", response_model=RespuestaMensaje)
def cambiar_password(db: DB, usuario: UsuarioActual, datos: CambioPassword):
    ServicioAuth(db).cambiar_password(usuario, datos)
    return RespuestaMensaje(mensaje="Contraseña actualizada.")
