"""Acceso a datos de categorias."""

from sqlalchemy import func, select

from app.models.categoria import Categoria
from app.models.producto import Producto
from app.repositories.base import RepositorioBase


class RepositorioCategoria(RepositorioBase[Categoria]):
    modelo = Categoria

    def obtener_por_slug(self, slug: str) -> Categoria | None:
        return self.obtener_por(slug=slug)

    def obtener_por_nombre(self, nombre: str) -> Categoria | None:
        consulta = select(Categoria).where(
            func.lower(Categoria.nombre) == nombre.strip().lower()
        )
        return self.db.execute(consulta).scalars().first()

    def listar_todas(self, *, solo_activas: bool = True) -> list[Categoria]:
        consulta = select(Categoria)
        if solo_activas:
            consulta = consulta.where(Categoria.activo.is_(True))
        return list(self.db.execute(consulta.order_by(Categoria.nombre)).scalars().all())

    def contar_productos(self, categoria_id: int, *, solo_activos: bool = True) -> int:
        """Cuantos productos cuelgan de la categoria (para bloquear el borrado)."""
        consulta = select(func.count()).select_from(Producto).where(
            Producto.categoria_id == categoria_id
        )
        if solo_activos:
            consulta = consulta.where(Producto.activo.is_(True))
        return int(self.db.execute(consulta).scalar_one())

    def slug_en_uso(self, slug: str, *, excluir_id: int | None = None) -> bool:
        consulta = select(func.count()).select_from(Categoria).where(Categoria.slug == slug)
        if excluir_id is not None:
            consulta = consulta.where(Categoria.id != excluir_id)
        return int(self.db.execute(consulta).scalar_one()) > 0
