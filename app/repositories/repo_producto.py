"""Acceso a datos de productos y consulta del catalogo.

La consulta del catalogo se resuelve con una subconsulta de agregados
sobre las variantes: asi los precios y el stock que se muestran
corresponden solo a las variantes que cumplen el filtro aplicado.
"""

from sqlalchemy import Select, and_, exists, func, or_, select
from sqlalchemy.orm import joinedload, selectinload

from app.models.producto import Producto
from app.models.variante import Variante
from app.models.venta import DetalleVenta
from app.repositories.base import RepositorioBase
from app.schemas.producto import FiltrosCatalogo


class RepositorioProducto(RepositorioBase[Producto]):
    modelo = Producto

    # ------------------------------------------------------------------
    # Lecturas puntuales
    # ------------------------------------------------------------------
    def obtener_por_slug(self, slug: str) -> Producto | None:
        consulta = (
            select(Producto)
            .where(Producto.slug == slug)
            .options(joinedload(Producto.categoria), selectinload(Producto.variantes))
        )
        return self.db.execute(consulta).scalars().unique().first()

    def obtener_con_variantes(self, producto_id: int) -> Producto | None:
        consulta = (
            select(Producto)
            .where(Producto.id == producto_id)
            .options(joinedload(Producto.categoria), selectinload(Producto.variantes))
        )
        return self.db.execute(consulta).scalars().unique().first()

    def slug_en_uso(self, slug: str, *, excluir_id: int | None = None) -> bool:
        consulta = select(func.count()).select_from(Producto).where(Producto.slug == slug)
        if excluir_id is not None:
            consulta = consulta.where(Producto.id != excluir_id)
        return int(self.db.execute(consulta).scalar_one()) > 0

    def tiene_ventas(self, producto_id: int) -> bool:
        """Regla dura: un producto con ventas no se borra fisicamente."""
        consulta = select(
            exists().where(
                and_(
                    DetalleVenta.variante_id == Variante.id,
                    Variante.producto_id == producto_id,
                )
            )
        )
        return bool(self.db.execute(consulta).scalar())

    # ------------------------------------------------------------------
    # Catalogo
    # ------------------------------------------------------------------
    def _condiciones_variante(self, filtros: FiltrosCatalogo) -> list:
        """Filtros que se aplican a nivel de variante (talla, color, precio)."""
        condiciones = [Variante.activo.is_(True)]

        if filtros.talla is not None:
            condiciones.append(Variante.talla == filtros.talla)
        if filtros.color:
            condiciones.append(func.lower(Variante.color) == filtros.color.lower())
        if filtros.precio_min is not None:
            condiciones.append(Variante.precio >= filtros.precio_min)
        if filtros.precio_max is not None:
            condiciones.append(Variante.precio <= filtros.precio_max)
        if filtros.solo_con_stock:
            condiciones.append(Variante.stock > 0)

        return condiciones

    def _condiciones_producto(self, filtros: FiltrosCatalogo) -> list:
        """Filtros que se aplican a nivel de producto."""
        condiciones = []

        if not filtros.incluir_inactivos:
            condiciones.append(Producto.activo.is_(True))
        if filtros.categoria_id is not None:
            condiciones.append(Producto.categoria_id == filtros.categoria_id)
        if filtros.genero is not None:
            condiciones.append(Producto.genero == filtros.genero)

        if filtros.busqueda:
            patron = f"%{filtros.busqueda.lower()}%"
            # La busqueda cubre nombre, marca, descripcion y tambien el SKU.
            coincide_sku = exists().where(
                and_(
                    Variante.producto_id == Producto.id,
                    func.lower(Variante.sku).like(patron),
                )
            )
            condiciones.append(
                or_(
                    func.lower(Producto.nombre).like(patron),
                    func.lower(func.coalesce(Producto.marca, "")).like(patron),
                    func.lower(func.coalesce(Producto.descripcion, "")).like(patron),
                    coincide_sku,
                )
            )

        return condiciones

    def _consulta_catalogo(self, filtros: FiltrosCatalogo) -> tuple[Select, object]:
        """Arma la consulta base del catalogo y devuelve tambien los agregados."""
        agregados = (
            select(
                Variante.producto_id.label("producto_id"),
                func.min(Variante.precio).label("precio_minimo"),
                func.max(Variante.precio).label("precio_maximo"),
                func.coalesce(func.sum(Variante.stock), 0).label("stock_total"),
            )
            .where(and_(*self._condiciones_variante(filtros)))
            .group_by(Variante.producto_id)
            .subquery()
        )

        # El join interno garantiza que solo salgan productos con al menos
        # una variante que cumpla el filtro.
        consulta = select(Producto).join(agregados, agregados.c.producto_id == Producto.id)

        condiciones = self._condiciones_producto(filtros)
        if condiciones:
            consulta = consulta.where(and_(*condiciones))

        return consulta, agregados

    def _aplicar_orden(self, consulta: Select, agregados, orden: str) -> Select:
        if orden == "precio_asc":
            return consulta.order_by(agregados.c.precio_minimo.asc(), Producto.nombre)
        if orden == "precio_desc":
            return consulta.order_by(agregados.c.precio_minimo.desc(), Producto.nombre)
        if orden == "nombre":
            return consulta.order_by(Producto.nombre.asc())
        if orden == "reciente":
            return consulta.order_by(Producto.creado_en.desc(), Producto.id.desc())
        # Relevancia: primero lo que tiene stock, luego alfabetico.
        return consulta.order_by(agregados.c.stock_total.desc(), Producto.nombre.asc())

    def buscar_catalogo(self, filtros: FiltrosCatalogo) -> tuple[list[tuple], int]:
        """Devuelve (filas, total).

        Cada fila es (Producto, precio_minimo, precio_maximo, stock_total).
        """
        consulta, agregados = self._consulta_catalogo(filtros)

        total = int(
            self.db.execute(
                select(func.count()).select_from(consulta.order_by(None).subquery())
            ).scalar_one()
        )

        consulta_datos = consulta.add_columns(
            agregados.c.precio_minimo,
            agregados.c.precio_maximo,
            agregados.c.stock_total,
        ).options(joinedload(Producto.categoria))

        consulta_datos = self._aplicar_orden(consulta_datos, agregados, filtros.orden)
        consulta_datos = consulta_datos.offset(filtros.offset).limit(filtros.tamano)

        filas = self.db.execute(consulta_datos).unique().all()
        return [tuple(fila) for fila in filas], total

    # ------------------------------------------------------------------
    # Datos auxiliares para los desplegables de filtro
    # ------------------------------------------------------------------
    def colores_disponibles(self) -> list[str]:
        consulta = (
            select(Variante.color)
            .join(Producto, Producto.id == Variante.producto_id)
            .where(Variante.activo.is_(True), Producto.activo.is_(True))
            .distinct()
            .order_by(Variante.color)
        )
        return list(self.db.execute(consulta).scalars().all())

    def tallas_disponibles(self) -> list:
        consulta = (
            select(Variante.talla)
            .join(Producto, Producto.id == Variante.producto_id)
            .where(Variante.activo.is_(True), Producto.activo.is_(True))
            .distinct()
        )
        return list(self.db.execute(consulta).scalars().all())

    def rango_precios(self) -> tuple:
        """Precio minimo y maximo de todo el catalogo, para el filtro de rango."""
        consulta = select(func.min(Variante.precio), func.max(Variante.precio)).where(
            Variante.activo.is_(True)
        )
        return self.db.execute(consulta).one()
