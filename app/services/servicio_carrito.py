"""Servicio del carrito de compra.

Agregar al carrito NO reserva stock: solo se avisa si la cantidad pedida
supera lo disponible en ese instante. La validacion vinculante ocurre al
confirmar la venta, dentro de la transaccion atomica.
"""

from decimal import Decimal

from sqlalchemy.orm import Session

from app.config import config
from app.exceptions import (
    RecursoNoEncontradoError,
    ReglaNegocioError,
    StockInsuficienteError,
)
from app.models.carrito import Carrito, ItemCarrito
from app.models.enums import EstadoCarrito
from app.models.usuario import Usuario
from app.repositories.repo_carrito import RepositorioCarrito
from app.repositories.repo_cliente import RepositorioCliente
from app.repositories.repo_variante import RepositorioVariante
from app.schemas.carrito import ItemCarritoAgregar, ResumenCarrito
from app.utils.dinero import CERO, desglosar_igv, redondear


class ServicioCarrito:
    def __init__(self, db: Session):
        self.db = db
        self.repo = RepositorioCarrito(db)
        self.repo_variante = RepositorioVariante(db)
        self.repo_cliente = RepositorioCliente(db)

    # ------------------------------------------------------------------
    # Obtencion del carrito
    # ------------------------------------------------------------------
    def obtener_o_crear(self, usuario: Usuario) -> Carrito:
        """Devuelve el carrito abierto del vendedor, creandolo si no existe."""
        carrito = self.repo.obtener_abierto(usuario.id)
        if carrito is not None:
            return carrito

        carrito = Carrito(usuario_id=usuario.id, estado=EstadoCarrito.ABIERTO)
        try:
            self.repo.agregar(carrito)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return carrito

    def obtener_actual(self, usuario: Usuario) -> Carrito | None:
        return self.repo.obtener_abierto(usuario.id)

    def contar_articulos(self, usuario: Usuario) -> int:
        return self.repo.contar_articulos(usuario.id)

    # ------------------------------------------------------------------
    # Manipulacion de lineas
    # ------------------------------------------------------------------
    def agregar_item(self, usuario: Usuario, datos: ItemCarritoAgregar) -> ItemCarrito:
        """Agrega una variante. Si ya estaba, suma la cantidad a la linea."""
        variante = self.repo_variante.obtener(datos.variante_id)
        if variante is None:
            raise RecursoNoEncontradoError("Variante", datos.variante_id)

        if not variante.activo or not variante.producto.activo:
            raise ReglaNegocioError("La variante no está disponible para la venta.")

        carrito = self.obtener_o_crear(usuario)
        item = self.repo.obtener_item(carrito.id, variante.id)

        cantidad_final = (item.cantidad if item else 0) + datos.cantidad

        # Aviso temprano: evita llegar al checkout con una cantidad imposible.
        if cantidad_final > variante.stock:
            raise StockInsuficienteError(
                sku=variante.sku, solicitado=cantidad_final, disponible=variante.stock
            )

        try:
            if item is None:
                item = ItemCarrito(
                    carrito_id=carrito.id,
                    variante_id=variante.id,
                    cantidad=datos.cantidad,
                    precio_unitario=variante.precio,
                )
                self.repo.agregar_item(item)
            else:
                item.cantidad = cantidad_final
                # Se refresca el precio por si cambio desde que se agrego.
                item.precio_unitario = variante.precio
                self.db.flush()

            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return item

    def actualizar_cantidad(self, usuario: Usuario, item_id: int, cantidad: int) -> ItemCarrito:
        """Fija la cantidad exacta de una linea del carrito."""
        item = self._obtener_item_propio(usuario, item_id)

        if cantidad <= 0:
            raise ReglaNegocioError("La cantidad debe ser mayor que cero.")

        if cantidad > item.variante.stock:
            raise StockInsuficienteError(
                sku=item.variante.sku,
                solicitado=cantidad,
                disponible=item.variante.stock,
            )

        try:
            item.cantidad = cantidad
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return item

    def eliminar_item(self, usuario: Usuario, item_id: int) -> None:
        item = self._obtener_item_propio(usuario, item_id)
        try:
            self.repo.eliminar_item(item)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def vaciar(self, usuario: Usuario) -> None:
        carrito = self.repo.obtener_abierto(usuario.id)
        if carrito is None:
            return
        try:
            self.repo.vaciar(carrito)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def asignar_cliente(self, usuario: Usuario, cliente_id: int | None) -> Carrito:
        """Vincula (o desvincula) un cliente al carrito en curso."""
        carrito = self.obtener_o_crear(usuario)

        if cliente_id is not None and self.repo_cliente.obtener(cliente_id) is None:
            raise RecursoNoEncontradoError("Cliente", cliente_id)

        try:
            carrito.cliente_id = cliente_id
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return carrito

    # ------------------------------------------------------------------
    # Totales provisionales
    # ------------------------------------------------------------------
    def calcular_resumen(
        self, carrito: Carrito | None, descuento: Decimal = CERO
    ) -> ResumenCarrito:
        """Totales que se muestran antes de confirmar.

        El calculo vinculante lo rehace servicio_venta al cerrar la operacion.
        """
        if carrito is None or carrito.esta_vacio:
            return ResumenCarrito(
                cantidad_articulos=0,
                total_bruto=CERO,
                descuento_total=CERO,
                base_imponible=CERO,
                igv=CERO,
                total=CERO,
                tasa_igv=config.tasa_igv,
            )

        total_bruto = redondear(carrito.total_bruto)
        descuento = min(redondear(descuento), total_bruto)
        total = total_bruto - descuento
        base, igv = desglosar_igv(total, config.tasa_igv)

        return ResumenCarrito(
            cantidad_articulos=carrito.cantidad_articulos,
            total_bruto=total_bruto,
            descuento_total=descuento,
            base_imponible=base,
            igv=igv,
            total=total,
            tasa_igv=config.tasa_igv,
        )

    def lineas_sin_stock(self, carrito: Carrito | None) -> list[ItemCarrito]:
        """Lineas cuya cantidad ya supera el stock disponible."""
        if carrito is None:
            return []
        return [item for item in carrito.items if not item.stock_suficiente]

    # ------------------------------------------------------------------
    # Reglas internas
    # ------------------------------------------------------------------
    def _obtener_item_propio(self, usuario: Usuario, item_id: int) -> ItemCarrito:
        """Recupera una linea comprobando que pertenezca al carrito del usuario."""
        item = self.repo.obtener_item_por_id(item_id)
        if item is None:
            raise RecursoNoEncontradoError("Item del carrito", item_id)

        carrito = self.repo.obtener(item.carrito_id)
        if carrito is None or carrito.usuario_id != usuario.id:
            # No se distingue "no existe" de "no es tuyo": misma respuesta.
            raise RecursoNoEncontradoError("Item del carrito", item_id)

        return item
