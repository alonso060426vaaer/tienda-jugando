"""Acceso a datos de devoluciones."""

from sqlalchemy import func, select
from sqlalchemy.orm import joinedload, selectinload

from app.models.devolucion import DetalleDevolucion, Devolucion
from app.repositories.base import RepositorioBase


class RepositorioDevolucion(RepositorioBase[Devolucion]):
    modelo = Devolucion

    def obtener_completa(self, devolucion_id: int) -> Devolucion | None:
        consulta = (
            select(Devolucion)
            .where(Devolucion.id == devolucion_id)
            .options(
                joinedload(Devolucion.venta),
                joinedload(Devolucion.usuario),
                selectinload(Devolucion.detalles),
            )
        )
        return self.db.execute(consulta).scalars().unique().first()

    def listar_por_venta(self, venta_id: int) -> list[Devolucion]:
        consulta = (
            select(Devolucion)
            .where(Devolucion.venta_id == venta_id)
            .options(selectinload(Devolucion.detalles))
            .order_by(Devolucion.id)
        )
        return list(self.db.execute(consulta).scalars().unique().all())

    def listar(self, *, offset: int = 0, limite: int = 20) -> tuple[list[Devolucion], int]:
        total = int(
            self.db.execute(select(func.count()).select_from(Devolucion)).scalar_one()
        )
        consulta = (
            select(Devolucion)
            .options(joinedload(Devolucion.venta), joinedload(Devolucion.usuario))
            .order_by(Devolucion.fecha.desc(), Devolucion.id.desc())
            .offset(offset)
            .limit(limite)
        )
        return list(self.db.execute(consulta).scalars().unique().all()), total

    def siguiente_numero(self) -> int:
        return int(
            self.db.execute(select(func.count()).select_from(Devolucion)).scalar_one()
        ) + 1

    def agregar_detalle(self, detalle: DetalleDevolucion) -> DetalleDevolucion:
        self.db.add(detalle)
        self.db.flush()
        return detalle
