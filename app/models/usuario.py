"""Modelo de usuario del sistema (administrador o vendedor)."""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import RolUsuario

if TYPE_CHECKING:
    from app.models.carrito import Carrito
    from app.models.devolucion import Devolucion
    from app.models.movimiento_inventario import MovimientoInventario
    from app.models.venta import Venta


class Usuario(Base, TimestampMixin):
    """Persona que opera el sistema. Su rol define que puede hacer."""

    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    nombre_completo: Mapped[str] = mapped_column(String(120), nullable=False)
    # Nunca se guarda la contrasena en claro: solo el hash bcrypt.
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    rol: Mapped[RolUsuario] = mapped_column(
        Enum(RolUsuario, native_enum=False, length=20),
        default=RolUsuario.VENDEDOR,
        nullable=False,
    )
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # --- Relaciones ---
    ventas: Mapped[list["Venta"]] = relationship(back_populates="usuario")
    carritos: Mapped[list["Carrito"]] = relationship(back_populates="usuario")
    devoluciones: Mapped[list["Devolucion"]] = relationship(back_populates="usuario")
    movimientos: Mapped[list["MovimientoInventario"]] = relationship(back_populates="usuario")

    @property
    def es_admin(self) -> bool:
        return self.rol == RolUsuario.ADMIN

    @property
    def es_vendedor(self) -> bool:
        return self.rol == RolUsuario.VENDEDOR
