"""Acceso a datos de la bitacora de inventario (kardex)."""

from datetime import datetime, time

from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app.models.movimiento_inventario import MovimientoInventario
from app.models.variante import Variante
from app.repositories.base import RepositorioBase
from app.schemas.inventario import FiltrosMovimiento


class RepositorioInventario(RepositorioBase[MovimientoInventario]):
    modelo = MovimientoInventario

    def buscar(self, filtros: FiltrosMovimiento) -> tuple[list[MovimientoInventario], int]:
        consulta = select(MovimientoInventario)

        if filtros.variante_id is not None:
            consulta = consulta.where(MovimientoInventario.variante_id == filtros.variante_id)
        if filtros.producto_id is not None:
            consulta = consulta.join(
                Variante, Variante.id == MovimientoInventario.variante_id
            ).where(Variante.producto_id == filtros.producto_id)
        if filtros.tipo is not None:
            consulta = consulta.where(MovimientoInventario.tipo == filtros.tipo)
        if filtros.desde is not None:
            consulta = consulta.where(
                MovimientoInventario.creado_en >= datetime.combine(filtros.desde, time.min)
            )
        if filtros.hasta is not None:
            consulta = consulta.where(
                MovimientoInventario.creado_en <= datetime.combine(filtros.hasta, time.max)
            )

        total = int(
            self.db.execute(
                select(func.count()).select_from(consulta.order_by(None).subquery())
            ).scalar_one()
        )

        consulta = (
            consulta.options(
                joinedload(MovimientoInventario.variante).joinedload(Variante.producto),
                joinedload(MovimientoInventario.usuario),
            )
            .order_by(MovimientoInventario.creado_en.desc(), MovimientoInventario.id.desc())
            .offset(filtros.offset)
            .limit(filtros.tamano)
        )
        return list(self.db.execute(consulta).scalars().unique().all()), total

    def listar_por_variante(
        self, variante_id: int, *, limite: int = 50
    ) -> list[MovimientoInventario]:
        """Kardex de una variante concreta."""
        consulta = (
            select(MovimientoInventario)
            .where(MovimientoInventario.variante_id == variante_id)
            .options(joinedload(MovimientoInventario.usuario))
            .order_by(MovimientoInventario.id.desc())
            .limit(limite)
        )
        return list(self.db.execute(consulta).scalars().unique().all())

    def listar_por_referencia(
        self, referencia_tipo, referencia_id: int
    ) -> list[MovimientoInventario]:
        """Movimientos generados por un documento concreto (venta o devolucion)."""
        consulta = (
            select(MovimientoInventario)
            .where(
                MovimientoInventario.referencia_tipo == referencia_tipo,
                MovimientoInventario.referencia_id == referencia_id,
            )
            .order_by(MovimientoInventario.id)
        )
        return list(self.db.execute(consulta).scalars().unique().all())
