"""Esquemas de usuario."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.enums import RolUsuario
from app.schemas.common import EsquemaBase


class UsuarioBase(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    nombre_completo: str = Field(min_length=3, max_length=120)
    rol: RolUsuario = RolUsuario.VENDEDOR
    activo: bool = True

    @field_validator("username")
    @classmethod
    def _normalizar_username(cls, valor: str) -> str:
        limpio = valor.strip().lower()
        if not limpio.isalnum() and "_" not in limpio and "." not in limpio:
            raise ValueError("El usuario solo admite letras, numeros, punto y guion bajo")
        return limpio


class UsuarioCrear(UsuarioBase):
    """Alta de usuario. La contrasena se hashea en el servicio."""

    password: str = Field(min_length=8, max_length=72)


class UsuarioActualizar(BaseModel):
    """Actualizacion parcial: solo se tocan los campos enviados."""

    email: EmailStr | None = None
    nombre_completo: str | None = Field(default=None, min_length=3, max_length=120)
    rol: RolUsuario | None = None
    activo: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=72)


class UsuarioLeer(EsquemaBase):
    id: int
    username: str
    email: str
    nombre_completo: str
    rol: RolUsuario
    activo: bool
    creado_en: datetime
    actualizado_en: datetime
