"""Esquemas de producto y filtros del catalogo."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.enums import Genero, Talla
from app.schemas.categoria import CategoriaResumen
from app.schemas.common import EsquemaBase
from app.schemas.variante import VarianteResumen

ORDENES_VALIDOS = ("relevancia", "precio_asc", "precio_desc", "nombre", "reciente")


class ProductoBase(BaseModel):
    nombre: str = Field(min_length=2, max_length=140)
    categoria_id: int = Field(gt=0)
    descripcion: str | None = Field(default=None, max_length=4000)
    marca: str | None = Field(default=None, max_length=80)
    genero: Genero = Genero.UNISEX
    activo: bool = True

    @field_validator("nombre")
    @classmethod
    def _limpiar_nombre(cls, valor: str) -> str:
        limpio = " ".join(valor.split())
        if not limpio:
            raise ValueError("El nombre del producto no puede estar vacio")
        return limpio

    @field_validator("marca")
    @classmethod
    def _limpiar_marca(cls, valor: str | None) -> str | None:
        return " ".join(valor.split()) if valor else None


class ProductoCrear(ProductoBase):
    """El slug y la imagen los resuelve el servicio."""


class ProductoActualizar(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=140)
    categoria_id: int | None = Field(default=None, gt=0)
    descripcion: str | None = Field(default=None, max_length=4000)
    marca: str | None = Field(default=None, max_length=80)
    genero: Genero | None = None
    activo: bool | None = None


class ProductoLeer(EsquemaBase):
    id: int
    categoria_id: int
    nombre: str
    slug: str
    descripcion: str | None
    marca: str | None
    genero: Genero
    imagen: str | None
    activo: bool
    creado_en: datetime
    actualizado_en: datetime


class ProductoDetalle(ProductoLeer):
    """Producto con su categoria y todas sus variantes."""

    categoria: CategoriaResumen
    variantes: list[VarianteResumen] = Field(default_factory=list)


class ProductoCatalogo(EsquemaBase):
    """Ficha resumida que se pinta en la grilla del catalogo."""

    id: int
    nombre: str
    slug: str
    marca: str | None
    genero: Genero
    imagen: str | None
    categoria: CategoriaResumen
    precio_minimo: Decimal | None = None
    precio_maximo: Decimal | None = None
    stock_total: int = 0


class FiltrosCatalogo(BaseModel):
    """Criterios de busqueda del catalogo. Todos son opcionales."""

    busqueda: str | None = Field(default=None, max_length=120)
    categoria_id: int | None = Field(default=None, gt=0)
    talla: Talla | None = None
    color: str | None = Field(default=None, max_length=40)
    genero: Genero | None = None
    precio_min: Decimal | None = Field(default=None, ge=Decimal("0"))
    precio_max: Decimal | None = Field(default=None, ge=Decimal("0"))
    solo_con_stock: bool = False
    incluir_inactivos: bool = False
    orden: str = Field(default="relevancia")
    pagina: int = Field(default=1, ge=1)
    tamano: int = Field(default=12, ge=1, le=100)

    @field_validator("busqueda", "color")
    @classmethod
    def _limpiar_texto(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpio = " ".join(valor.split())
        return limpio or None

    @field_validator("orden")
    @classmethod
    def _validar_orden(cls, valor: str) -> str:
        # Un orden desconocido no debe romper la pagina: se ignora.
        return valor if valor in ORDENES_VALIDOS else "relevancia"

    @model_validator(mode="after")
    def _validar_rango_precio(self) -> "FiltrosCatalogo":
        if (
            self.precio_min is not None
            and self.precio_max is not None
            and self.precio_min > self.precio_max
        ):
            raise ValueError("El precio minimo no puede ser mayor que el precio maximo")
        return self

    @property
    def offset(self) -> int:
        return (self.pagina - 1) * self.tamano

    def sin_paginacion(self) -> dict:
        """Filtros activos, para reconstruir los enlaces del paginador.

        Se traduce cada campo al nombre real del parametro de la URL
        (la busqueda viaja como "q"), de modo que al cambiar de pagina
        no se pierda ningun filtro aplicado.
        """
        equivalencias = {"busqueda": "q"}
        datos = self.model_dump(exclude_none=True, exclude={"pagina", "tamano"})
        activos: dict = {}

        for campo, valor in datos.items():
            if valor is False or valor == "" or valor == "relevancia":
                continue
            clave = equivalencias.get(campo, campo)
            activos[clave] = valor.value if hasattr(valor, "value") else str(valor)

        return activos
