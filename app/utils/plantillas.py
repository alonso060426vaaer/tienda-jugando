"""Configuracion de Jinja2 y helper de renderizado.

Centraliza los datos que toda pagina necesita (usuario, carrito, flashes)
para que ninguna vista tenga que acordarse de pasarlos.
"""

from datetime import datetime
from decimal import Decimal

from fastapi import Request
from fastapi.templating import Jinja2Templates

from app.config import DIRECTORIO_RAIZ, config
from app.models.enums import (
    EstadoVenta,
    Genero,
    MetodoPago,
    RolUsuario,
    Talla,
    TipoDocumento,
    TipoMovimiento,
    etiqueta_talla,
)
from app.utils.dinero import redondear
from app.utils.flash import obtener_flashes
from app.utils.ilustraciones import color_hex, ilustracion_producto

templates = Jinja2Templates(directory=str(DIRECTORIO_RAIZ / "app" / "templates"))


# ----------------------------------------------------------------------
# Filtros de plantilla
# ----------------------------------------------------------------------
def filtro_moneda(valor) -> str:
    """Formatea un importe: 89.9 -> 'S/ 89.90'."""
    if valor is None:
        return f"{config.simbolo_moneda} 0.00"
    return f"{config.simbolo_moneda} {redondear(valor):,.2f}"


def filtro_numero(valor) -> str:
    if valor is None:
        return "0"
    return f"{int(valor):,}"


def filtro_fecha(valor, formato: str = "%d/%m/%Y") -> str:
    if not isinstance(valor, datetime):
        return str(valor or "")
    return valor.strftime(formato)


def filtro_fecha_hora(valor) -> str:
    return filtro_fecha(valor, "%d/%m/%Y %H:%M")


def filtro_porcentaje(valor) -> str:
    if valor is None:
        return "0%"
    return f"{(Decimal(str(valor)) * 100).normalize():f}%"


templates.env.filters["moneda"] = filtro_moneda
templates.env.filters["numero"] = filtro_numero
templates.env.filters["fecha"] = filtro_fecha
templates.env.filters["fecha_hora"] = filtro_fecha_hora
templates.env.filters["porcentaje"] = filtro_porcentaje
templates.env.filters["talla"] = etiqueta_talla

# ----------------------------------------------------------------------
# Variables globales disponibles en todas las plantillas
# ----------------------------------------------------------------------
templates.env.globals.update(
    {
        "app_name": config.app_name,
        "simbolo_moneda": config.simbolo_moneda,
        "porcentaje_igv": config.porcentaje_igv,
        "TALLAS": list(Talla),
        "GENEROS": list(Genero),
        "METODOS_PAGO": list(MetodoPago),
        "TIPOS_DOCUMENTO": list(TipoDocumento),
        "ESTADOS_VENTA": list(EstadoVenta),
        "TIPOS_MOVIMIENTO": list(TipoMovimiento),
        "ROLES": list(RolUsuario),
        "ilustracion_producto": ilustracion_producto,
        "color_hex": color_hex,
    }
)


def renderizar(
    request: Request,
    plantilla: str,
    contexto: dict | None = None,
    status_code: int = 200,
):
    """Renderiza una plantilla inyectando el contexto comun."""
    datos = {
        "request": request,
        "usuario": getattr(request.state, "usuario", None),
        "items_carrito": getattr(request.state, "items_carrito", 0),
        "flashes": obtener_flashes(request),
        "ahora": datetime.now(),
    }
    datos.update(contexto or {})

    return templates.TemplateResponse(
        request=request, name=plantilla, context=datos, status_code=status_code
    )
