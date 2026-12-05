"""Vistas de acceso: login y logout."""

from fastapi import APIRouter, Form, Request, status
from fastapi.responses import RedirectResponse

from app.dependencies import DB, UsuarioOpcional
from app.exceptions import ErrorDominio
from app.schemas.auth import SolicitudLogin
from app.security import cerrar_sesion, destino_seguro, iniciar_sesion
from app.services.servicio_auth import ServicioAuth
from app.utils.flash import ERROR, EXITO, flash
from app.utils.plantillas import renderizar

router = APIRouter(tags=["Acceso"])


def _inicio_de(usuario) -> str:
    """Donde empieza cada rol: el admin en su panel, el vendedor vendiendo."""
    return "/admin" if usuario.es_admin else "/carrito"


@router.get("/login")
def mostrar_login(request: Request, usuario: UsuarioOpcional, siguiente: str = "/"):
    """Formulario de acceso. Si ya hay sesion, se salta directo al destino."""
    if usuario is not None:
        destino = destino_seguro(siguiente)
        if destino == "/":
            destino = _inicio_de(usuario)
        return RedirectResponse(destino, status_code=status.HTTP_303_SEE_OTHER)
    return renderizar(request, "auth/login.html", {"siguiente": destino_seguro(siguiente)})


@router.post("/login")
def procesar_login(
    request: Request,
    db: DB,
    username: str = Form(...),
    password: str = Form(...),
    siguiente: str = Form("/"),
):
    """Valida las credenciales y abre la sesion."""
    try:
        credenciales = SolicitudLogin(username=username, password=password)
        usuario = ServicioAuth(db).autenticar(credenciales)
    except ErrorDominio as error:
        # El login se re-renderiza con el aviso, sin perder el destino.
        flash(request, error.mensaje, ERROR)
        return renderizar(
            request,
            "auth/login.html",
            {"siguiente": destino_seguro(siguiente), "username": username},
            status_code=error.status_code,
        )

    iniciar_sesion(request, usuario.id)
    flash(request, f"Hola, {usuario.nombre_completo.split()[0]}. Sesión iniciada.", EXITO)

    # Solo se admiten destinos internos, para evitar redirecciones abiertas.
    destino = destino_seguro(siguiente)
    if destino == "/":
        destino = _inicio_de(usuario)
    return RedirectResponse(destino, status_code=status.HTTP_303_SEE_OTHER)


@router.get("/logout")
@router.post("/logout")
def procesar_logout(request: Request):
    cerrar_sesion(request)
    flash(request, "Sesión cerrada correctamente.", EXITO)
    return RedirectResponse("/login", status_code=status.HTTP_303_SEE_OTHER)
