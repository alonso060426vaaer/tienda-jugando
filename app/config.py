"""Configuracion central de la aplicacion.

Todos los valores se leen de variables de entorno (archivo .env).
Ningun valor de negocio esta escrito a mano dentro del codigo.
"""

from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Raiz del proyecto (carpeta que contiene a "app/")
DIRECTORIO_RAIZ = Path(__file__).resolve().parent.parent


class Configuracion(BaseSettings):
    """Valores de configuracion tipados y validados."""

    model_config = SettingsConfigDict(
        env_file=DIRECTORIO_RAIZ / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Aplicacion ---
    app_name: str = "Tienda de Ropa"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = "cambiar-esta-clave"
    session_max_age: int = 28800

    # --- Base de datos ---
    database_url: str = "sqlite:///./tienda.db"
    database_echo: bool = False

    # --- Reglas de negocio ---
    tasa_igv: Decimal = Decimal("0.18")
    moneda: str = "PEN"
    simbolo_moneda: str = "S/"
    serie_venta: str = "V001"
    serie_devolucion: str = "D001"
    stock_critico_default: int = 5

    # --- Carga de imagenes ---
    upload_dir: str = "app/static/uploads/productos"
    max_upload_size_mb: int = 5
    extensiones_permitidas: str = ".jpg,.jpeg,.png,.webp"

    # --- Paginacion ---
    items_por_pagina: int = 12

    # --- Administrador inicial (usado solo por el seed) ---
    admin_username: str = "admin"
    admin_email: str = "admin@tienda.pe"
    admin_password: str = "Admin123!"

    @field_validator("tasa_igv")
    @classmethod
    def _validar_tasa_igv(cls, valor: Decimal) -> Decimal:
        """La tasa se expresa como fraccion: 0.18 equivale al 18%."""
        if valor < 0 or valor >= 1:
            raise ValueError("TASA_IGV debe estar entre 0 y 1 (ej. 0.18 para 18%)")
        return valor

    @field_validator("database_url")
    @classmethod
    def _anclar_sqlite_al_proyecto(cls, valor: str) -> str:
        """Una ruta SQLite relativa se toma desde la raiz del proyecto.

        Si no, arrancar el servidor desde otra carpeta crea una base vacia nueva
        y parece que se perdieron todos los datos.
        """
        prefijo = "sqlite:///"
        if not valor.startswith(prefijo) or valor == "sqlite:///:memory:":
            return valor
        ruta = Path(valor[len(prefijo):])
        if ruta.is_absolute():
            return valor
        return prefijo + (DIRECTORIO_RAIZ / ruta).resolve().as_posix()

    @field_validator("items_por_pagina")
    @classmethod
    def _validar_items_por_pagina(cls, valor: int) -> int:
        if valor < 1 or valor > 100:
            raise ValueError("ITEMS_POR_PAGINA debe estar entre 1 y 100")
        return valor

    # ------------------------------------------------------------------
    # Propiedades derivadas
    # ------------------------------------------------------------------
    @property
    def es_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def es_produccion(self) -> bool:
        return self.app_env.lower() in {"production", "prod"}

    @property
    def ruta_uploads(self) -> Path:
        """Ruta absoluta de la carpeta donde se guardan las imagenes."""
        ruta = Path(self.upload_dir)
        if not ruta.is_absolute():
            ruta = DIRECTORIO_RAIZ / ruta
        return ruta

    @property
    def lista_extensiones(self) -> set[str]:
        """Extensiones de imagen permitidas, normalizadas en minusculas."""
        return {
            ext.strip().lower()
            for ext in self.extensiones_permitidas.split(",")
            if ext.strip()
        }

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def porcentaje_igv(self) -> Decimal:
        """La tasa expresada en porcentaje, para mostrarla en los comprobantes."""
        return (self.tasa_igv * Decimal(100)).normalize()


@lru_cache
def obtener_configuracion() -> Configuracion:
    """Devuelve la configuracion como singleton (se lee del .env una sola vez)."""
    return Configuracion()


config = obtener_configuracion()
