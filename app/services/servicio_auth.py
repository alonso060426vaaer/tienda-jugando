"""Servicio de autenticacion y gestion de usuarios."""

from sqlalchemy.orm import Session

from app.exceptions import (
    CredencialesInvalidasError,
    RecursoNoEncontradoError,
    ReglaNegocioError,
    UsuarioInactivoError,
    ValorDuplicadoError,
)
from app.models.enums import RolUsuario
from app.models.usuario import Usuario
from app.repositories.repo_usuario import RepositorioUsuario
from app.schemas.auth import CambioPassword, SolicitudLogin
from app.schemas.usuario import UsuarioActualizar, UsuarioCrear
from app.security import hashear_password, verificar_password


class ServicioAuth:
    def __init__(self, db: Session):
        self.db = db
        self.repo = RepositorioUsuario(db)

    # ------------------------------------------------------------------
    # Autenticacion
    # ------------------------------------------------------------------
    def autenticar(self, credenciales: SolicitudLogin) -> Usuario:
        """Valida usuario y contrasena. Lanza excepcion si algo falla."""
        usuario = self.repo.obtener_por_username(credenciales.username)

        # Se verifica el hash incluso si el usuario no existe, para no
        # revelar por tiempo de respuesta que usuarios estan registrados.
        hash_referencia = usuario.password_hash if usuario else "$2b$12$" + "x" * 53
        password_correcto = verificar_password(credenciales.password, hash_referencia)

        if usuario is None or not password_correcto:
            raise CredencialesInvalidasError()

        if not usuario.activo:
            raise UsuarioInactivoError()

        return usuario

    def obtener_usuario_sesion(self, usuario_id: int | None) -> Usuario | None:
        """Recupera el usuario de la cookie de sesion. None si ya no es valido."""
        if usuario_id is None:
            return None
        usuario = self.repo.obtener(usuario_id)
        if usuario is None or not usuario.activo:
            return None
        return usuario

    # ------------------------------------------------------------------
    # Gestion de usuarios
    # ------------------------------------------------------------------
    def crear_usuario(self, datos: UsuarioCrear) -> Usuario:
        if self.repo.obtener_por_username(datos.username):
            raise ValorDuplicadoError("usuario", datos.username)
        if self.repo.obtener_por_email(str(datos.email)):
            raise ValorDuplicadoError("email", datos.email)

        usuario = Usuario(
            username=datos.username,
            email=str(datos.email).lower(),
            nombre_completo=datos.nombre_completo,
            password_hash=hashear_password(datos.password),
            rol=datos.rol,
            activo=datos.activo,
        )

        try:
            self.repo.agregar(usuario)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return usuario

    def actualizar_usuario(self, usuario_id: int, datos: UsuarioActualizar) -> Usuario:
        usuario = self.repo.obtener(usuario_id)
        if usuario is None:
            raise RecursoNoEncontradoError("Usuario", usuario_id)

        cambios = datos.model_dump(exclude_unset=True, exclude_none=True)

        nuevo_email = cambios.pop("email", None)
        if nuevo_email:
            existente = self.repo.obtener_por_email(str(nuevo_email))
            if existente and existente.id != usuario.id:
                raise ValorDuplicadoError("email", nuevo_email)
            cambios["email"] = str(nuevo_email).lower()

        password_plano = cambios.pop("password", None)
        if password_plano:
            cambios["password_hash"] = hashear_password(password_plano)

        # No se permite dejar el sistema sin ningun administrador activo.
        self._validar_ultimo_administrador(usuario, cambios)

        try:
            self.repo.actualizar(usuario, cambios)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return usuario

    def cambiar_password(self, usuario: Usuario, datos: CambioPassword) -> Usuario:
        if not verificar_password(datos.password_actual, usuario.password_hash):
            raise CredencialesInvalidasError("La contraseña actual no es correcta.")

        try:
            usuario.password_hash = hashear_password(datos.password_nuevo)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return usuario

    def listar(self, texto: str | None = None) -> list[Usuario]:
        return self.repo.buscar(texto)

    def obtener(self, usuario_id: int) -> Usuario:
        usuario = self.repo.obtener(usuario_id)
        if usuario is None:
            raise RecursoNoEncontradoError("Usuario", usuario_id)
        return usuario

    # ------------------------------------------------------------------
    # Reglas internas
    # ------------------------------------------------------------------
    def _validar_ultimo_administrador(self, usuario: Usuario, cambios: dict) -> None:
        """Impide desactivar o degradar al ultimo administrador activo."""
        if not usuario.es_admin:
            return

        pierde_rol = cambios.get("rol") not in (None, RolUsuario.ADMIN)
        se_desactiva = cambios.get("activo") is False

        if (pierde_rol or se_desactiva) and self.repo.contar_administradores_activos() <= 1:
            raise ReglaNegocioError(
                "No se puede desactivar ni degradar al único administrador activo."
            )
