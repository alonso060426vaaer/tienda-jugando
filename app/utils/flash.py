"""Mensajes flash: avisos de un solo uso guardados en la sesion."""

CLAVE_FLASH = "_flash"

EXITO = "exito"
ERROR = "error"
AVISO = "aviso"
INFO = "info"


def flash(request, mensaje: str, categoria: str = INFO) -> None:
    """Encola un mensaje que se mostrara en la siguiente pagina renderizada."""
    mensajes = request.session.setdefault(CLAVE_FLASH, [])
    mensajes.append({"mensaje": mensaje, "categoria": categoria})
    request.session[CLAVE_FLASH] = mensajes


def obtener_flashes(request) -> list[dict]:
    """Devuelve los mensajes pendientes y los elimina de la sesion."""
    if not hasattr(request, "session"):
        return []
    return request.session.pop(CLAVE_FLASH, [])
