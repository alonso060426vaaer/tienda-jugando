"""Esquemas de cliente."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.models.enums import TipoDocumento
from app.schemas.common import EsquemaBase

# Longitudes validas por tipo de documento (minimo, maximo).
LONGITUDES_DOCUMENTO = {
    TipoDocumento.DNI: (8, 8),
    TipoDocumento.RUC: (11, 11),
    TipoDocumento.CE: (9, 12),
}


class ClienteBase(BaseModel):
    tipo_documento: TipoDocumento = TipoDocumento.DNI
    numero_documento: str | None = Field(default=None, max_length=20)
    nombre_completo: str = Field(min_length=3, max_length=140)
    email: EmailStr | None = None
    telefono: str | None = Field(default=None, max_length=20)
    direccion: str | None = Field(default=None, max_length=500)
    activo: bool = True

    @field_validator("numero_documento")
    @classmethod
    def _limpiar_documento(cls, valor: str | None) -> str | None:
        if not valor:
            return None
        limpio = valor.strip().replace(" ", "").replace("-", "")
        if not limpio.isalnum():
            raise ValueError("El numero de documento contiene caracteres invalidos")
        return limpio

    @field_validator("nombre_completo")
    @classmethod
    def _limpiar_nombre(cls, valor: str) -> str:
        return " ".join(valor.split())

    @model_validator(mode="after")
    def _validar_longitud_documento(self) -> "ClienteBase":
        """Comprueba la coherencia entre el tipo y el numero de documento."""
        if self.tipo_documento == TipoDocumento.SIN_DOCUMENTO:
            self.numero_documento = None
            return self

        if self.numero_documento is None:
            return self

        minimo, maximo = LONGITUDES_DOCUMENTO.get(self.tipo_documento, (1, 20))
        if not minimo <= len(self.numero_documento) <= maximo:
            raise ValueError(
                f"Un {self.tipo_documento.value} debe tener entre "
                f"{minimo} y {maximo} caracteres"
            )
        return self


class ClienteCrear(ClienteBase):
    pass


class ClienteActualizar(BaseModel):
    tipo_documento: TipoDocumento | None = None
    numero_documento: str | None = Field(default=None, max_length=20)
    nombre_completo: str | None = Field(default=None, min_length=3, max_length=140)
    email: EmailStr | None = None
    telefono: str | None = Field(default=None, max_length=20)
    direccion: str | None = Field(default=None, max_length=500)
    activo: bool | None = None


class ClienteLeer(EsquemaBase):
    id: int
    tipo_documento: TipoDocumento
    numero_documento: str | None
    nombre_completo: str
    email: str | None
    telefono: str | None
    direccion: str | None
    activo: bool
    creado_en: datetime
    actualizado_en: datetime


class ClienteResumen(EsquemaBase):
    id: int
    nombre_completo: str
    numero_documento: str | None
