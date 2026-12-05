"""Esquemas de autenticacion."""

from pydantic import BaseModel, Field

from app.models.enums import RolUsuario
from app.schemas.common import EsquemaBase


class SolicitudLogin(BaseModel):
    """Credenciales enviadas desde el formulario de acceso."""

    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=1, max_length=72)


class UsuarioSesion(EsquemaBase):
    """Datos del usuario logueado que se exponen a las vistas y a la API."""

    id: int
    username: str
    nombre_completo: str
    email: str
    rol: RolUsuario
    activo: bool


class CambioPassword(BaseModel):
    """Cambio de contrasena del propio usuario."""

    password_actual: str = Field(min_length=1, max_length=72)
    password_nuevo: str = Field(min_length=8, max_length=72)
