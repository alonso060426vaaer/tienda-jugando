"""Consultas agregadas para los reportes gerenciales.

Las expresiones de fecha se resuelven segun el motor activo, de modo que
el mismo reporte funciona en SQLite y en PostgreSQL sin cambios.
"""

from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.devolucion import Devolucion
from app.models.enums import EstadoVenta
from app.models.producto import Producto
from app.models.variante import Variante
from app.models.venta import DetalleVenta, Venta

FORMATOS_SQLITE = {"dia": "%Y-%m-%d", "mes": "%Y-%m"}
FORMATOS_POSTGRES = {"dia": "YYYY-MM-DD", "mes": "YYYY-MM"}

# Estados que cuentan como venta efectiva en los reportes.
ESTADOS_VIGENTES = (
    EstadoVenta.COMPLETADA,
    EstadoVenta.DEVUELTA_PARCIAL,
    EstadoVenta.DEVUELTA,
)


class RepositorioReporte:
    """No hereda de RepositorioBase: aqui no hay una unica entidad."""

    def __init__(self, db: Session):
        self.db = db

    # ------------------------------------------------------------------
    # Ayudas internas
    # ------------------------------------------------------------------
    @property
    def _dialecto(self) -> str:
        return self.db.get_bind().dialect.name

    def _expresion_periodo(self, agrupacion: str):
        """Devuelve la expresion SQL que agrupa por dia o por mes."""
        if self._dialecto == "sqlite":
            return func.strftime(FORMATOS_SQLITE.get(agrupacion, "%Y-%m-%d"), Venta.fecha)
        return func.to_char(Venta.fecha, FORMATOS_POSTGRES.get(agrupacion, "YYYY-MM-DD"))

    def _filtrar_rango(self, consulta, desde: date | None, hasta: date | None, columna=None):
        columna = columna if columna is not None else Venta.fecha
        if desde is not None:
            consulta = consulta.where(columna >= datetime.combine(desde, time.min))
        if hasta is not None:
            consulta = consulta.where(columna <= datetime.combine(hasta, time.max))
        return consulta

    # ------------------------------------------------------------------
    # Reporte 1: ventas por fecha
    # ------------------------------------------------------------------
    def ventas_por_fecha(
        self,
        desde: date | None = None,
        hasta: date | None = None,
        agrupacion: str = "dia",
        usuario_id: int | None = None,
    ) -> list[tuple]:
        """Devuelve (periodo, cantidad_ventas, articulos, total)."""
        periodo = self._expresion_periodo(agrupacion).label("periodo")

        articulos = (
            select(func.coalesce(func.sum(DetalleVenta.cantidad), 0))
            .where(DetalleVenta.venta_id == Venta.id)
            .correlate(Venta)
            .scalar_subquery()
        )

        consulta = (
            select(
                periodo,
                func.count(Venta.id).label("cantidad_ventas"),
                func.coalesce(func.sum(articulos), 0).label("articulos"),
                func.coalesce(func.sum(Venta.total), 0).label("total"),
            )
            .where(Venta.estado.in_(ESTADOS_VIGENTES))
            .group_by(periodo)
            .order_by(periodo)
        )

        if usuario_id is not None:
            consulta = consulta.where(Venta.usuario_id == usuario_id)
        consulta = self._filtrar_rango(consulta, desde, hasta)

        return list(self.db.execute(consulta).all())

    # ------------------------------------------------------------------
    # Reporte 2: productos mas vendidos
    # ------------------------------------------------------------------
    def productos_mas_vendidos(
        self,
        desde: date | None = None,
        hasta: date | None = None,
        limite: int = 10,
    ) -> list[tuple]:
        """Ranking por unidades netas (vendidas menos devueltas)."""
        unidades_netas = func.sum(DetalleVenta.cantidad - DetalleVenta.cantidad_devuelta)

        consulta = (
            select(
                DetalleVenta.variante_id,
                DetalleVenta.sku_snapshot,
                DetalleVenta.nombre_producto_snapshot,
                DetalleVenta.talla_snapshot,
                DetalleVenta.color_snapshot,
                unidades_netas.label("unidades"),
                func.coalesce(func.sum(DetalleVenta.total_linea), 0).label("total"),
            )
            .join(Venta, Venta.id == DetalleVenta.venta_id)
            .where(Venta.estado.in_(ESTADOS_VIGENTES))
            .group_by(
                DetalleVenta.variante_id,
                DetalleVenta.sku_snapshot,
                DetalleVenta.nombre_producto_snapshot,
                DetalleVenta.talla_snapshot,
                DetalleVenta.color_snapshot,
            )
            .having(unidades_netas > 0)
            .order_by(unidades_netas.desc())
            .limit(limite)
        )
        consulta = self._filtrar_rango(consulta, desde, hasta)

        return list(self.db.execute(consulta).all())

    # ------------------------------------------------------------------
    # Reporte 3: stock critico
    # ------------------------------------------------------------------
    def stock_critico(self, limite: int | None = None) -> list[tuple]:
        """Variantes activas en o por debajo de su stock minimo."""
        consulta = (
            select(Variante, Producto)
            .join(Producto, Producto.id == Variante.producto_id)
            .where(
                Variante.activo.is_(True),
                Producto.activo.is_(True),
                Variante.stock <= Variante.stock_minimo,
            )
            .order_by(Variante.stock.asc(), Producto.nombre.asc())
        )
        if limite:
            consulta = consulta.limit(limite)
        return list(self.db.execute(consulta).unique().all())

    # ------------------------------------------------------------------
    # Resumen para el panel principal
    # ------------------------------------------------------------------
    def resumen_ventas(self, desde: date | None = None, hasta: date | None = None) -> tuple:
        """(cantidad, total, igv, articulos) del periodo consultado."""
        articulos = (
            select(func.coalesce(func.sum(DetalleVenta.cantidad), 0))
            .join(Venta, Venta.id == DetalleVenta.venta_id)
            .where(Venta.estado.in_(ESTADOS_VIGENTES))
        )
        articulos = self._filtrar_rango(articulos, desde, hasta)
        total_articulos = int(self.db.execute(articulos).scalar_one() or 0)

        cabecera = select(
            func.count(Venta.id),
            func.coalesce(func.sum(Venta.total), 0),
            func.coalesce(func.sum(Venta.igv), 0),
        ).where(Venta.estado.in_(ESTADOS_VIGENTES))
        cabecera = self._filtrar_rango(cabecera, desde, hasta)

        cantidad, total, igv = self.db.execute(cabecera).one()
        return int(cantidad or 0), total or Decimal("0.00"), igv or Decimal("0.00"), total_articulos

    def resumen_devoluciones(
        self, desde: date | None = None, hasta: date | None = None
    ) -> tuple:
        """(cantidad, total_devuelto) del periodo consultado."""
        consulta = select(
            func.count(Devolucion.id),
            func.coalesce(func.sum(Devolucion.total_devuelto), 0),
        )
        consulta = self._filtrar_rango(consulta, desde, hasta, columna=Devolucion.fecha)

        cantidad, total = self.db.execute(consulta).one()
        return int(cantidad or 0), total or Decimal("0.00")

    def contar_productos_activos(self) -> int:
        consulta = select(func.count()).select_from(Producto).where(Producto.activo.is_(True))
        return int(self.db.execute(consulta).scalar_one())

    def ventas_por_metodo_pago(
        self, desde: date | None = None, hasta: date | None = None
    ) -> list[tuple]:
        """Distribucion de la facturacion por forma de pago."""
        consulta = (
            select(
                Venta.metodo_pago,
                func.count(Venta.id),
                func.coalesce(func.sum(Venta.total), 0),
            )
            .where(Venta.estado.in_(ESTADOS_VIGENTES))
            .group_by(Venta.metodo_pago)
            .order_by(func.sum(Venta.total).desc())
        )
        consulta = self._filtrar_rango(consulta, desde, hasta)
        return list(self.db.execute(consulta).all())

    def ventas_por_categoria(
        self, desde: date | None = None, hasta: date | None = None, limite: int = 10
    ) -> list[tuple]:
        """Facturacion agrupada por categoria del catalogo."""
        from app.models.categoria import Categoria

        consulta = (
            select(
                Categoria.nombre,
                func.coalesce(func.sum(DetalleVenta.cantidad), 0),
                func.coalesce(func.sum(DetalleVenta.total_linea), 0),
            )
            .join(Venta, Venta.id == DetalleVenta.venta_id)
            .join(Variante, Variante.id == DetalleVenta.variante_id)
            .join(Producto, Producto.id == Variante.producto_id)
            .join(Categoria, Categoria.id == Producto.categoria_id)
            .where(Venta.estado.in_(ESTADOS_VIGENTES))
            .group_by(Categoria.nombre)
            .order_by(func.sum(DetalleVenta.total_linea).desc())
            .limit(limite)
        )
        consulta = self._filtrar_rango(consulta, desde, hasta)
        return list(self.db.execute(consulta).all())
