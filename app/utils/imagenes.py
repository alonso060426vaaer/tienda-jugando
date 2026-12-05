"""Validacion y guardado de las imagenes de producto."""

import uuid
from pathlib import Path

from app.config import config
from app.exceptions import ArchivoInvalidoError

FIRMAS_VALIDAS = (
    b"\xff\xd8\xff",       # JPEG
    b"\x89PNG\r\n\x1a\n",  # PNG
    b"RIFF",               # WEBP (contenedor RIFF)
)


def _validar_extension(nombre_archivo: str) -> str:
    extension = Path(nombre_archivo).suffix.lower()
    if extension not in config.lista_extensiones:
        permitidas = ", ".join(sorted(config.lista_extensiones))
        raise ArchivoInvalidoError(
            f"Extension '{extension}' no permitida. Use: {permitidas}."
        )
    return extension


def _validar_contenido(contenido: bytes) -> None:
    if not contenido:
        raise ArchivoInvalidoError("El archivo esta vacio.")

    if len(contenido) > config.max_upload_bytes:
        raise ArchivoInvalidoError(
            f"El archivo supera el maximo de {config.max_upload_size_mb} MB."
        )

    # Comprobacion de firma: evita que se suba un ejecutable renombrado a .jpg.
    if not any(contenido.startswith(firma) for firma in FIRMAS_VALIDAS):
        raise ArchivoInvalidoError("El contenido del archivo no es una imagen valida.")


def guardar_imagen(contenido: bytes, nombre_original: str, slug: str) -> str:
    """Guarda la imagen en disco y devuelve la ruta relativa para la plantilla.

    El nombre final incluye un sufijo aleatorio para evitar colisiones y
    para que el navegador no sirva una version cacheada tras un reemplazo.
    """
    extension = _validar_extension(nombre_original)
    _validar_contenido(contenido)

    config.ruta_uploads.mkdir(parents=True, exist_ok=True)
    nombre_final = f"{slug}-{uuid.uuid4().hex[:8]}{extension}"
    (config.ruta_uploads / nombre_final).write_bytes(contenido)

    return f"uploads/productos/{nombre_final}"


def eliminar_imagen(ruta_relativa: str | None) -> None:
    """Borra del disco una imagen previamente guardada. Nunca lanza excepcion."""
    if not ruta_relativa:
        return
    archivo = config.ruta_uploads / Path(ruta_relativa).name
    try:
        archivo.unlink(missing_ok=True)
    except OSError:
        # Un archivo huerfano no debe tumbar la operacion de negocio.
        pass
