"""Esquemas transversales: paginacion, respuestas de error y filtros base."""

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class EsquemaBase(BaseModel):
    """Base de lectura: permite construir el esquema desde un modelo ORM."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ParametrosPaginacion(BaseModel):
    """Parametros de paginacion aceptados en las consultas."""

    pagina: int = Field(default=1, ge=1, description="Numero de pagina, empieza en 1")
    tamano: int = Field(default=12, ge=1, le=100, description="Elementos por pagina")

    @property
    def offset(self) -> int:
        return (self.pagina - 1) * self.tamano


class Pagina(BaseModel, Generic[T]):
    """Contenedor generico de resultados paginados."""

    items: list[T]
    total: int = Field(description="Total de registros que cumplen el filtro")
    pagina: int
    tamano: int

    @property
    def total_paginas(self) -> int:
        if self.total == 0:
            return 1
        return -(-self.total // self.tamano)

    @property
    def hay_anterior(self) -> bool:
        return self.pagina > 1

    @property
    def hay_siguiente(self) -> bool:
        return self.pagina < self.total_paginas

    @classmethod
    def construir(cls, items: list[T], total: int, pagina: int, tamano: int) -> "Pagina[T]":
        return cls(items=items, total=total, pagina=pagina, tamano=tamano)


class RespuestaError(BaseModel):
    """Formato unico de error para toda la API."""

    codigo: str = Field(description="Identificador estable del error")
    mensaje: str = Field(description="Descripcion legible para el usuario")
    detalles: dict = Field(default_factory=dict)


class RespuestaMensaje(BaseModel):
    """Respuesta simple de confirmacion."""

    mensaje: str
    exito: bool = True
