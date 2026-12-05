"""Dependencias compartidas por los endpoints.

Aqui vive la unica logica que puede aparecer cerca de un endpoint:
resolver la sesion y comprobar permisos. Todo lo demas es del servicio.
"""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.database import obtener_db
from app.exceptions import NoAutenticadoError, SinPermisosError
from app.models.enums import RolUsuario
from app.models.usuario import Usuario
from app.security import obtener_usuario_id_de_sesion
from app.services.servicio_auth import ServicioAuth

# Alias para no repetir Depends(obtener_db) en cada firma.
DB = Annotated[Session, Depends(obtener_db)]


def obtener_usuario_opcional(request: Request, db: DB) -> Usuario | None:
    """Usuario logueado, o None si no hay sesion valida.

    Se cachea en request.state para que varias dependencias en el mismo
    request no repitan la consulta.
    """
    if getattr(request.state, "usuario_resuelto", False):
        return request.state.usuario

    usuario = ServicioAuth(db).obtener_usuario_sesion(obtener_usuario_id_de_sesion(request))

    request.state.usuario = usuario
    request.state.usuario_resuelto = True
    return usuario


def obtener_usuario_actual(
    usuario: Annotated[Usuario | None, Depends(obtener_usuario_opcional)],
) -> Usuario:
    """Exige sesion activa. Lanza NoAutenticadoError si no la hay."""
    if usuario is None:
        raise NoAutenticadoError()
    return usuario


def requiere_rol(*roles: RolUsuario) -> Callable:
    """Fabrica de dependencias que restringe el acceso por rol."""

    def verificador(
        usuario: Annotated[Usuario, Depends(obtener_usuario_actual)],
    ) -> Usuario:
        if usuario.rol not in roles:
            permitidos = ", ".join(rol.etiqueta for rol in roles)
            raise SinPermisosError(
                f"Esta seccion requiere el perfil: {permitidos}."
            )
        return usuario

    return verificador


# --- Atajos de uso frecuente ---
UsuarioActual = Annotated[Usuario, Depends(obtener_usuario_actual)]
UsuarioOpcional = Annotated[Usuario | None, Depends(obtener_usuario_opcional)]
SoloAdmin = Annotated[Usuario, Depends(requiere_rol(RolUsuario.ADMIN))]
SoloVendedor = Annotated[Usuario, Depends(requiere_rol(RolUsuario.VENDEDOR))]
AdminOVendedor = Annotated[
    Usuario, Depends(requiere_rol(RolUsuario.ADMIN, RolUsuario.VENDEDOR))
]
