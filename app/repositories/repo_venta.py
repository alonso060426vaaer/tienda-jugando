"""Acceso a datos de ventas."""

from datetime import datetime, time

from sqlalchemy import func, or_, select
from sqlalchemy.orm import joinedload, selectinload

from app.models.venta import DetalleVenta, Venta
from app.repositories.base import RepositorioBase
from app.schemas.venta import FiltrosVenta


class RepositorioVenta(RepositorioBase[Venta]):
    modelo = Venta

    # ------------------------------------------------------------------
    # Lecturas
    # ------------------------------------------------------------------
    def obtener_completa(self, venta_id: int) -> Venta | None:
        """Venta con cliente, vendedor, lineas y devoluciones cargadas."""
        consulta = (
            select(Venta)
            .where(Venta.id == venta_id)
            .options(
                joinedload(Venta.cliente),
                joinedload(Venta.usuario),
                selectinload(Venta.detalles),
                selectinload(Venta.devoluciones),
            )
        )
        return self.db.execute(consulta).scalars().unique().first()

    def obtener_por_codigo(self, codigo: str) -> Venta | None:
        consulta = (
            select(Venta)
            .where(Venta.codigo == codigo.strip().upper())
            .options(selectinload(Venta.detalles))
        )
        return self.db.execute(consulta).scalars().unique().first()

    def obtener_detalle(self, detalle_id: int) -> DetalleVenta | None:
        return self.db.get(DetalleVenta, detalle_id)

    def siguiente_numero(self) -> int:
        """Correlativo de la siguiente venta."""
        return int(self.db.execute(select(func.count()).select_from(Venta)).scalar_one()) + 1

    def codigo_en_uso(self, codigo: str) -> bool:
        consulta = select(func.count()).select_from(Venta).where(Venta.codigo == codigo)
        return int(self.db.execute(consulta).scalar_one()) > 0

    # ------------------------------------------------------------------
    # Listado con filtros
    # ------------------------------------------------------------------
    def _aplicar_filtros(self, consulta, filtros: FiltrosVenta):
        if filtros.cliente_id is not None:
            consulta = consulta.where(Venta.cliente_id == filtros.cliente_id)
        if filtros.usuario_id is not None:
            consulta = consulta.where(Venta.usuario_id == filtros.usuario_id)
        if filtros.estado is not None:
            consulta = consulta.where(Venta.estado == filtros.estado)
        if filtros.metodo_pago is not None:
            consulta = consulta.where(Venta.metodo_pago == filtros.metodo_pago)
        if filtros.desde is not None:
            consulta = consulta.where(Venta.fecha >= datetime.combine(filtros.desde, time.min))
        if filtros.hasta is not None:
            consulta = consulta.where(Venta.fecha <= datetime.combine(filtros.hasta, time.max))
        if filtros.busqueda:
            patron = f"%{filtros.busqueda.strip().lower()}%"
            consulta = consulta.where(func.lower(Venta.codigo).like(patron))
        return consulta

    def buscar(self, filtros: FiltrosVenta) -> tuple[list[Venta], int]:
        consulta = self._aplicar_filtros(select(Venta), filtros)

        total = int(
            self.db.execute(
                select(func.count()).select_from(consulta.order_by(None).subquery())
            ).scalar_one()
        )

        consulta = (
            consulta.options(
                joinedload(Venta.cliente),
                joinedload(Venta.usuario),
                selectinload(Venta.detalles),
            )
            .order_by(Venta.fecha.desc(), Venta.id.desc())
            .offset(filtros.offset)
            .limit(filtros.tamano)
        )
        return list(self.db.execute(consulta).scalars().unique().all()), total

    def listar_recientes(self, limite: int = 5) -> list[Venta]:
        consulta = (
            select(Venta)
            .options(joinedload(Venta.cliente), joinedload(Venta.usuario))
            .order_by(Venta.fecha.desc(), Venta.id.desc())
            .limit(limite)
        )
        return list(self.db.execute(consulta).scalars().unique().all())

    def agregar_detalle(self, detalle: DetalleVenta) -> DetalleVenta:
        self.db.add(detalle)
        self.db.flush()
        return detalle
