"""Servicio de ventas: el punto critico del sistema.

Confirmar una venta es una operacion atomica. Dentro de una unica
transaccion se valida el stock, se crea el comprobante, se descuenta el
inventario y se cierra el carrito. Si cualquier paso falla, se revierte
todo y la base queda exactamente como estaba.
"""

from decimal import Decimal

from sqlalchemy.orm import Session

from app.config import config
from app.exceptions import (
    CarritoVacioError,
    RecursoNoEncontradoError,
    ReglaNegocioError,
    StockInsuficienteError,
    VentaNoAnulableError,
)
from app.models.carrito import Carrito
from app.models.enums import EstadoCarrito, EstadoVenta, TipoMovimiento, TipoReferencia
from app.models.usuario import Usuario
from app.models.venta import DetalleVenta, Venta
from app.repositories.repo_carrito import RepositorioCarrito
from app.repositories.repo_cliente import RepositorioCliente
from app.repositories.repo_variante import RepositorioVariante
from app.repositories.repo_venta import RepositorioVenta
from app.schemas.venta import FiltrosVenta, VentaConfirmar
from app.services.servicio_inventario import ServicioInventario
from app.utils.dinero import CERO, desglosar_igv, redondear, repartir_descuento
from app.utils.sku import generar_correlativo


class ServicioVenta:
    def __init__(self, db: Session):
        self.db = db
        self.repo = RepositorioVenta(db)
        self.repo_carrito = RepositorioCarrito(db)
        self.repo_variante = RepositorioVariante(db)
        self.repo_cliente = RepositorioCliente(db)
        self.servicio_inventario = ServicioInventario(db)

    # ==================================================================
    # CONFIRMAR VENTA (transaccion atomica)
    # ==================================================================
    def confirmar_venta(self, usuario: Usuario, datos: VentaConfirmar) -> Venta:
        """Convierte el carrito abierto del vendedor en una venta cerrada.

        Pasos, todos dentro de la misma transaccion:
          1. Bloquear las variantes implicadas
          2. Validar disponibilidad y estado de cada una
          3. Calcular importes, descuento e IGV
          4. Crear la cabecera y sus lineas con snapshot historico
          5. Descontar stock generando un movimiento por linea
          6. Marcar el carrito como convertido
        """
        carrito = self.repo_carrito.obtener_abierto(usuario.id)
        if carrito is None or carrito.esta_vacio:
            raise CarritoVacioError()

        cliente_id = self._resolver_cliente(carrito, datos)

        try:
            venta = self._construir_venta(carrito, usuario, datos, cliente_id)
            carrito.estado = EstadoCarrito.CONVERTIDO
            self.db.flush()
            self.db.commit()
        except Exception:
            # Un fallo en cualquier punto deshace tambien el descuento de stock.
            self.db.rollback()
            raise

        return self.repo.obtener_completa(venta.id)

    def _construir_venta(
        self,
        carrito: Carrito,
        usuario: Usuario,
        datos: VentaConfirmar,
        cliente_id: int | None,
    ) -> Venta:
        """Nucleo de la venta. Se ejecuta siempre dentro de una transaccion."""
        # --- 1. Bloqueo de filas ---
        ids_variantes = [item.variante_id for item in carrito.items]
        variantes = self.repo_variante.obtener_para_actualizar(ids_variantes)

        # --- 2. Validacion de cada linea ---
        for item in carrito.items:
            variante = variantes.get(item.variante_id)

            if variante is None:
                raise RecursoNoEncontradoError("Variante", item.variante_id)

            if not variante.activo:
                raise ReglaNegocioError(
                    f"La variante {variante.sku} fue desactivada y no puede venderse."
                )

            # Regla dura: no se vende sin stock.
            if variante.stock < item.cantidad:
                raise StockInsuficienteError(
                    sku=variante.sku,
                    solicitado=item.cantidad,
                    disponible=variante.stock,
                )

        # --- 3. Importes ---
        # Se usa el precio congelado en el carrito: es el que el vendedor
        # tenia a la vista y el que se le mostro al cliente.
        importes_linea = [
            redondear(item.precio_unitario * Decimal(item.cantidad)) for item in carrito.items
        ]
        total_bruto = redondear(sum(importes_linea, CERO))

        descuento_total = redondear(datos.descuento_total)
        if descuento_total > total_bruto:
            raise ReglaNegocioError(
                "El descuento no puede superar el importe total de la venta."
            )

        total = total_bruto - descuento_total
        base_imponible, igv = desglosar_igv(total, config.tasa_igv)

        # --- 4. Cabecera ---
        venta = Venta(
            codigo=self._generar_codigo(),
            cliente_id=cliente_id,
            usuario_id=usuario.id,
            total_bruto=total_bruto,
            descuento_total=descuento_total,
            base_imponible=base_imponible,
            igv=igv,
            tasa_igv=config.tasa_igv,
            total=total,
            metodo_pago=datos.metodo_pago,
            estado=EstadoVenta.COMPLETADA,
            observaciones=datos.observaciones,
        )
        self.repo.agregar(venta)

        # --- 5. Lineas y descuento de stock ---
        descuentos_linea = repartir_descuento(descuento_total, importes_linea)

        for item, importe, descuento in zip(
            carrito.items, importes_linea, descuentos_linea, strict=True
        ):
            variante = variantes[item.variante_id]

            detalle = DetalleVenta(
                venta_id=venta.id,
                variante_id=variante.id,
                cantidad=item.cantidad,
                precio_unitario=item.precio_unitario,
                descuento=descuento,
                total_linea=importe - descuento,
                cantidad_devuelta=0,
                sku_snapshot=variante.sku,
                nombre_producto_snapshot=variante.producto.nombre,
                talla_snapshot=variante.talla.value,
                color_snapshot=variante.color,
            )
            self.repo.agregar_detalle(detalle)

            # El stock solo se mueve a traves del servicio de inventario.
            self.servicio_inventario.registrar_salida(
                variante=variante,
                cantidad=item.cantidad,
                tipo=TipoMovimiento.VENTA,
                usuario_id=usuario.id,
                motivo=f"Venta {venta.codigo}",
                referencia_tipo=TipoReferencia.VENTA,
                referencia_id=venta.id,
            )

        return venta

    # ==================================================================
    # ANULACION (repone todo el stock)
    # ==================================================================
    def anular_venta(self, venta_id: int, usuario: Usuario, motivo: str) -> Venta:
        """Anula una venta completa y devuelve al almacen todo lo vendido."""
        venta = self.obtener(venta_id)

        if not venta.es_anulable:
            raise VentaNoAnulableError(
                "Solo puede anularse una venta completada y sin devoluciones previas. "
                f"Estado actual: {venta.estado.etiqueta}."
            )

        try:
            ids_variantes = [detalle.variante_id for detalle in venta.detalles]
            variantes = self.repo_variante.obtener_para_actualizar(ids_variantes)

            for detalle in venta.detalles:
                variante = variantes.get(detalle.variante_id)
                if variante is None:
                    raise RecursoNoEncontradoError("Variante", detalle.variante_id)

                self.servicio_inventario.registrar_entrada(
                    variante=variante,
                    cantidad=detalle.cantidad,
                    tipo=TipoMovimiento.ANULACION,
                    usuario_id=usuario.id,
                    motivo=f"Anulacion de la venta {venta.codigo}: {motivo}",
                    referencia_tipo=TipoReferencia.VENTA,
                    referencia_id=venta.id,
                )

            venta.estado = EstadoVenta.ANULADA
            observacion = f"ANULADA: {motivo}"
            venta.observaciones = (
                f"{venta.observaciones}\n{observacion}" if venta.observaciones else observacion
            )

            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return venta

    # ==================================================================
    # Consultas
    # ==================================================================
    def obtener(self, venta_id: int) -> Venta:
        venta = self.repo.obtener_completa(venta_id)
        if venta is None:
            raise RecursoNoEncontradoError("Venta", venta_id)
        return venta

    def obtener_por_codigo(self, codigo: str) -> Venta:
        venta = self.repo.obtener_por_codigo(codigo)
        if venta is None:
            raise RecursoNoEncontradoError("Venta", codigo)
        return venta

    def buscar(self, filtros: FiltrosVenta) -> tuple[list[Venta], int]:
        return self.repo.buscar(filtros)

    def listar_recientes(self, limite: int = 5) -> list[Venta]:
        return self.repo.listar_recientes(limite)

    # ==================================================================
    # Reglas internas
    # ==================================================================
    def _resolver_cliente(self, carrito: Carrito, datos: VentaConfirmar) -> int | None:
        """El cliente enviado en el formulario manda sobre el del carrito."""
        cliente_id = datos.cliente_id if datos.cliente_id is not None else carrito.cliente_id

        if cliente_id is not None and self.repo_cliente.obtener(cliente_id) is None:
            raise RecursoNoEncontradoError("Cliente", cliente_id)

        return cliente_id

    def _generar_codigo(self) -> str:
        """Correlativo unico del comprobante, con reintento ante colision."""
        numero = self.repo.siguiente_numero()

        for intento in range(numero, numero + 1000):
            codigo = generar_correlativo(config.serie_venta, intento)
            if not self.repo.codigo_en_uso(codigo):
                return codigo

        raise ReglaNegocioError("No se pudo generar un correlativo libre para la venta.")
