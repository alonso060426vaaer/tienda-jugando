"""Esquemas de categoria."""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import EsquemaBase


class CategoriaBase(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)
    descripcion: str | None = Field(default=None, max_length=1000)
    activo: bool = True

    @field_validator("nombre")
    @classmethod
    def _limpiar_nombre(cls, valor: str) -> str:
        limpio = " ".join(valor.split())
        if not limpio:
            raise ValueError("El nombre de la categoria no puede estar vacio")
        return limpio


class CategoriaCrear(CategoriaBase):
    """El slug lo calcula el servicio a partir del nombre."""


class CategoriaActualizar(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=80)
    descripcion: str | None = Field(default=None, max_length=1000)
    activo: bool | None = None


class CategoriaLeer(EsquemaBase):
    id: int
    nombre: str
    slug: str
    descripcion: str | None
    activo: bool
    creado_en: datetime
    actualizado_en: datetime


class CategoriaResumen(EsquemaBase):
    """Version ligera para selectores y filtros del catalogo."""

    id: int
    nombre: str
    slug: str
