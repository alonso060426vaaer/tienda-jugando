"""Acceso a datos de variantes, incluido el bloqueo de filas para la venta."""

from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.orm import joinedload

from app.models.producto import Producto
from app.models.variante import Variante
from app.models.venta import DetalleVenta
from app.repositories.base import RepositorioBase


class RepositorioVariante(RepositorioBase[Variante]):
    modelo = Variante

    # ------------------------------------------------------------------
    # Lecturas
    # ------------------------------------------------------------------
    def obtener_por_sku(self, sku: str) -> Variante | None:
        consulta = (
            select(Variante)
            .where(func.upper(Variante.sku) == sku.strip().upper())
            .options(joinedload(Variante.producto))
        )
        return self.db.execute(consulta).scalars().unique().first()

    def sku_en_uso(self, sku: str, *, excluir_id: int | None = None) -> bool:
        consulta = select(func.count()).select_from(Variante).where(
            func.upper(Variante.sku) == sku.strip().upper()
        )
        if excluir_id is not None:
            consulta = consulta.where(Variante.id != excluir_id)
        return int(self.db.execute(consulta).scalar_one()) > 0

    def combinacion_en_uso(
        self, producto_id: int, talla, color: str, *, excluir_id: int | None = None
    ) -> bool:
        """Comprueba la unicidad de talla + color dentro de un producto."""
        consulta = select(func.count()).select_from(Variante).where(
            Variante.producto_id == producto_id,
            Variante.talla == talla,
            func.lower(Variante.color) == color.strip().lower(),
        )
        if excluir_id is not None:
            consulta = consulta.where(Variante.id != excluir_id)
        return int(self.db.execute(consulta).scalar_one()) > 0

    def listar_por_producto(
        self, producto_id: int, *, solo_activas: bool = False
    ) -> list[Variante]:
        consulta = select(Variante).where(Variante.producto_id == producto_id)
        if solo_activas:
            consulta = consulta.where(Variante.activo.is_(True))
        consulta = consulta.order_by(Variante.talla, Variante.color)
        return list(self.db.execute(consulta).scalars().unique().all())

    def contar_por_producto(self, producto_id: int) -> int:
        return self.contar(producto_id=producto_id)

    def siguiente_secuencia(self, producto_id: int) -> int:
        """Numero correlativo que usara el generador de SKU del producto."""
        return self.contar_por_producto(producto_id) + 1

    def tiene_ventas(self, variante_id: int) -> bool:
        consulta = select(exists().where(DetalleVenta.variante_id == variante_id))
        return bool(self.db.execute(consulta).scalar())

    # ------------------------------------------------------------------
    # Bloqueo para operaciones de stock
    # ------------------------------------------------------------------
    def obtener_para_actualizar(self, ids: list[int]) -> dict[int, Variante]:
        """Carga las variantes bloqueando sus filas cuando el motor lo permite.

        En PostgreSQL emite SELECT ... FOR UPDATE, evitando que dos ventas
        simultaneas lean el mismo stock. SQLite no lo soporta, pero ya
        serializa las escrituras a nivel de fichero.
        """
        if not ids:
            return {}

        consulta = select(Variante).where(Variante.id.in_(ids))
        dialecto = self.db.get_bind().dialect.name
        if dialecto != "sqlite":
            consulta = consulta.with_for_update()

        variantes = self.db.execute(consulta).scalars().unique().all()
        return {variante.id: variante for variante in variantes}

    # ------------------------------------------------------------------
    # Inventario
    # ------------------------------------------------------------------
    def listar_stock_critico(self, limite: int | None = None) -> list[Variante]:
        """Variantes activas cuyo stock cayo al umbral minimo o por debajo."""
        consulta = (
            select(Variante)
            .join(Producto, Producto.id == Variante.producto_id)
            .where(
                Variante.activo.is_(True),
                Producto.activo.is_(True),
                Variante.stock <= Variante.stock_minimo,
            )
            .options(joinedload(Variante.producto).joinedload(Producto.categoria))
            .order_by(Variante.stock.asc(), Variante.sku.asc())
        )
        if limite:
            consulta = consulta.limit(limite)
        return list(self.db.execute(consulta).scalars().unique().all())

    def contar_stock_critico(self) -> int:
        consulta = (
            select(func.count())
            .select_from(Variante)
            .join(Producto, Producto.id == Variante.producto_id)
            .where(
                Variante.activo.is_(True),
                Producto.activo.is_(True),
                Variante.stock <= Variante.stock_minimo,
            )
        )
        return int(self.db.execute(consulta).scalar_one())

    def valor_inventario(self):
        """Valorizacion del stock a precio de venta."""
        consulta = select(
            func.coalesce(func.sum(Variante.stock * Variante.precio), 0)
        ).where(Variante.activo.is_(True))
        return self.db.execute(consulta).scalar_one()

    def buscar(self, texto: str, *, limite: int = 20) -> list[Variante]:
        """Busqueda rapida por SKU o nombre de producto, para el punto de venta."""
        patron = f"%{texto.strip().lower()}%"
        consulta = (
            select(Variante)
            .join(Producto, Producto.id == Variante.producto_id)
            .where(
                Variante.activo.is_(True),
                Producto.activo.is_(True),
                or_(
                    func.lower(Variante.sku).like(patron),
                    func.lower(Producto.nombre).like(patron),
                    and_(
                        func.lower(Variante.color).like(patron),
                        Variante.stock > 0,
                    ),
                ),
            )
            .options(joinedload(Variante.producto))
            .order_by(Variante.stock.desc())
            .limit(limite)
        )
        return list(self.db.execute(consulta).scalars().unique().all())
