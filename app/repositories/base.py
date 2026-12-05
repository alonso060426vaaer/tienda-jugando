"""Repositorio generico con las operaciones CRUD comunes.

Regla de la capa: los repositorios NUNCA hacen commit ni rollback.
Solo hacen flush cuando necesitan que la base asigne un identificador.
El control de la transaccion pertenece a la capa de servicios.
"""

from typing import Any, Generic, TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.base import Base

ModeloT = TypeVar("ModeloT", bound=Base)


class RepositorioBase(Generic[ModeloT]):
    """Acceso a datos basico para cualquier modelo."""

    modelo: type[ModeloT]

    def __init__(self, db: Session):
        self.db = db

    # ------------------------------------------------------------------
    # Lectura
    # ------------------------------------------------------------------
    def obtener(self, identificador: int) -> ModeloT | None:
        """Busca por clave primaria. Devuelve None si no existe."""
        return self.db.get(self.modelo, identificador)

    def obtener_por(self, **criterios: Any) -> ModeloT | None:
        """Busca el primer registro que cumpla los criterios de igualdad."""
        consulta = select(self.modelo).filter_by(**criterios).limit(1)
        return self.db.execute(consulta).scalars().first()

    def listar(
        self,
        *,
        offset: int = 0,
        limite: int | None = None,
        orden=None,
        **criterios: Any,
    ) -> list[ModeloT]:
        """Lista registros filtrando por igualdad simple."""
        consulta = select(self.modelo)
        if criterios:
            consulta = consulta.filter_by(**criterios)
        if orden is not None:
            consulta = consulta.order_by(orden)
        if offset:
            consulta = consulta.offset(offset)
        if limite is not None:
            consulta = consulta.limit(limite)
        return list(self.db.execute(consulta).scalars().unique().all())

    def contar(self, **criterios: Any) -> int:
        """Cuenta registros que cumplen los criterios."""
        consulta = select(func.count()).select_from(self.modelo)
        if criterios:
            consulta = consulta.filter_by(**criterios)
        return int(self.db.execute(consulta).scalar_one())

    def existe(self, **criterios: Any) -> bool:
        return self.contar(**criterios) > 0

    # ------------------------------------------------------------------
    # Escritura
    # ------------------------------------------------------------------
    def agregar(self, instancia: ModeloT) -> ModeloT:
        """Agrega la instancia a la sesion y fuerza la asignacion del id."""
        self.db.add(instancia)
        self.db.flush()
        return instancia

    def agregar_todos(self, instancias: list[ModeloT]) -> list[ModeloT]:
        self.db.add_all(instancias)
        self.db.flush()
        return instancias

    def actualizar(self, instancia: ModeloT, datos: dict[str, Any]) -> ModeloT:
        """Aplica solo los campos presentes en el diccionario."""
        for campo, valor in datos.items():
            if hasattr(instancia, campo):
                setattr(instancia, campo, valor)
        self.db.flush()
        return instancia

    def eliminar(self, instancia: ModeloT) -> None:
        """Borrado fisico. Usar solo cuando no hay historico asociado."""
        self.db.delete(instancia)
        self.db.flush()

    # ------------------------------------------------------------------
    # Utilidades para consultas paginadas
    # ------------------------------------------------------------------
    def _contar_consulta(self, consulta: Select) -> int:
        """Cuenta las filas de una consulta arbitraria, sin traerlas."""
        subconsulta = consulta.order_by(None).options().subquery()
        return int(
            self.db.execute(select(func.count()).select_from(subconsulta)).scalar_one()
        )
