"""Utilidades de seguridad: hash de contrasenas y manejo de la sesion.

La autenticacion usa una cookie de sesion firmada (SessionMiddleware de
Starlette). No se guarda la contrasena en ningun momento, solo su hash bcrypt.
"""

import secrets

import bcrypt

# bcrypt trunca silenciosamente todo lo que pase de 72 bytes; lo hacemos explicito.
LONGITUD_MAXIMA_PASSWORD = 72
CLAVE_SESION_USUARIO = "usuario_id"


def hashear_password(password: str) -> str:
    """Devuelve el hash bcrypt de una contrasena en texto plano."""
    bytes_password = password.encode("utf-8")[:LONGITUD_MAXIMA_PASSWORD]
    return bcrypt.hashpw(bytes_password, bcrypt.gensalt()).decode("utf-8")


def verificar_password(password: str, hash_almacenado: str) -> bool:
    """Compara una contrasena en texto plano contra su hash almacenado."""
    if not password or not hash_almacenado:
        return False
    try:
        bytes_password = password.encode("utf-8")[:LONGITUD_MAXIMA_PASSWORD]
        return bcrypt.checkpw(bytes_password, hash_almacenado.encode("utf-8"))
    except (ValueError, TypeError):
        # Hash corrupto o con formato desconocido: se trata como fallo de login.
        return False


def generar_clave_secreta(longitud: int = 48) -> str:
    """Genera una clave apta para SECRET_KEY (utilidad de linea de comandos)."""
    return secrets.token_urlsafe(longitud)


def iniciar_sesion(request, usuario_id: int) -> None:
    """Guarda el identificador del usuario en la cookie de sesion firmada."""
    request.session[CLAVE_SESION_USUARIO] = usuario_id


def cerrar_sesion(request) -> None:
    """Vacia por completo la sesion del navegador."""
    request.session.clear()


def destino_seguro(destino: str | None, por_defecto: str = "/") -> str:
    """Solo deja pasar rutas internas.

    "//otro-sitio.com" y "/\\otro-sitio.com" empiezan con "/" pero el navegador
    los toma como otro dominio: serian una redireccion abierta.
    """
    if not destino or not destino.startswith("/") or destino.startswith(("//", "/\\")):
        return por_defecto
    return destino


def obtener_usuario_id_de_sesion(request) -> int | None:
    """Lee el identificador del usuario logueado, o None si no hay sesion."""
    valor = request.session.get(CLAVE_SESION_USUARIO)
    return int(valor) if valor is not None else None
