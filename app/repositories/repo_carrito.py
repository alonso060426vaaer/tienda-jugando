"""Acceso a datos del carrito de compra."""

from sqlalchemy import select
from sqlalchemy.orm import joinedload, selectinload

from app.models.carrito import Carrito, ItemCarrito
from app.models.enums import EstadoCarrito
from app.models.variante import Variante
from app.repositories.base import RepositorioBase


class RepositorioCarrito(RepositorioBase[Carrito]):
    modelo = Carrito

    def obtener_abierto(self, usuario_id: int) -> Carrito | None:
        """Carrito en curso del vendedor. Solo puede haber uno abierto."""
        consulta = (
            select(Carrito)
            .where(
                Carrito.usuario_id == usuario_id,
                Carrito.estado == EstadoCarrito.ABIERTO,
            )
            .options(
                selectinload(Carrito.items)
                .joinedload(ItemCarrito.variante)
                .joinedload(Variante.producto),
                joinedload(Carrito.cliente),
            )
            .order_by(Carrito.id.desc())
        )
        return self.db.execute(consulta).scalars().unique().first()

    def obtener_item(self, carrito_id: int, variante_id: int) -> ItemCarrito | None:
        """Linea existente para una variante, si ya fue agregada."""
        consulta = select(ItemCarrito).where(
            ItemCarrito.carrito_id == carrito_id,
            ItemCarrito.variante_id == variante_id,
        )
        return self.db.execute(consulta).scalars().first()

    def obtener_item_por_id(self, item_id: int) -> ItemCarrito | None:
        return self.db.get(ItemCarrito, item_id)

    def agregar_item(self, item: ItemCarrito) -> ItemCarrito:
        self.db.add(item)
        self.db.flush()
        return item

    def eliminar_item(self, item: ItemCarrito) -> None:
        self.db.delete(item)
        self.db.flush()

    def vaciar(self, carrito: Carrito) -> None:
        """Borra todas las lineas conservando el carrito."""
        for item in list(carrito.items):
            self.db.delete(item)
        carrito.items.clear()
        self.db.flush()

    def contar_articulos(self, usuario_id: int) -> int:
        """Cantidad total de unidades en el carrito abierto (para el navbar)."""
        carrito = self.obtener_abierto(usuario_id)
        return carrito.cantidad_articulos if carrito else 0
