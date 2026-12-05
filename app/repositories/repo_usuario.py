"""Acceso a datos de usuarios."""

from sqlalchemy import func, or_, select

from app.models.enums import RolUsuario
from app.models.usuario import Usuario
from app.repositories.base import RepositorioBase


class RepositorioUsuario(RepositorioBase[Usuario]):
    modelo = Usuario

    def obtener_por_username(self, username: str) -> Usuario | None:
        """Busca por nombre de usuario, sin distinguir mayusculas."""
        consulta = select(Usuario).where(func.lower(Usuario.username) == username.strip().lower())
        return self.db.execute(consulta).scalars().first()

    def obtener_por_email(self, email: str) -> Usuario | None:
        consulta = select(Usuario).where(func.lower(Usuario.email) == email.strip().lower())
        return self.db.execute(consulta).scalars().first()

    def buscar(self, texto: str | None = None, *, solo_activos: bool = False) -> list[Usuario]:
        consulta = select(Usuario)
        if solo_activos:
            consulta = consulta.where(Usuario.activo.is_(True))
        if texto:
            patron = f"%{texto.strip().lower()}%"
            consulta = consulta.where(
                or_(
                    func.lower(Usuario.username).like(patron),
                    func.lower(Usuario.nombre_completo).like(patron),
                    func.lower(Usuario.email).like(patron),
                )
            )
        consulta = consulta.order_by(Usuario.nombre_completo)
        return list(self.db.execute(consulta).scalars().all())

    def contar_administradores_activos(self) -> int:
        """Se usa para impedir que el sistema se quede sin administradores."""
        return self.contar(rol=RolUsuario.ADMIN, activo=True)
