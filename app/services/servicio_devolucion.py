"""Servicio de devoluciones: repone stock de forma atomica.

Una devolucion nunca modifica los importes de la venta original: el
comprobante emitido queda intacto. Lo que cambia es la cantidad devuelta
de cada linea, el estado de la venta y, por supuesto, el inventario.
"""

from decimal import Decimal

from sqlalchemy.orm import Session

from app.config import config
from app.exceptions import (
    DevolucionInvalidaError,
    RecursoNoEncontradoError,
    ReglaNegocioError,
)
from app.models.devolucion import DetalleDevolucion, Devolucion
from app.models.enums import EstadoVenta, TipoMovimiento, TipoReferencia
from app.models.usuario import Usuario
from app.models.venta import Venta
from app.repositories.repo_devolucion import RepositorioDevolucion
from app.repositories.repo_variante import RepositorioVariante
from app.repositories.repo_venta import RepositorioVenta
from app.schemas.devolucion import DevolucionCrear
from app.services.servicio_inventario import ServicioInventario
from app.utils.dinero import CERO, redondear
from app.utils.sku import generar_correlativo


class ServicioDevolucion:
    def __init__(self, db: Session):
        self.db = db
        self.repo = RepositorioDevolucion(db)
        self.repo_venta = RepositorioVenta(db)
        self.repo_variante = RepositorioVariante(db)
        self.servicio_inventario = ServicioInventario(db)

    # ==================================================================
    # REGISTRAR DEVOLUCION (transaccion atomica)
    # ==================================================================
    def registrar(self, usuario: Usuario, datos: DevolucionCrear) -> Devolucion:
        """Registra la devolucion y repone el stock de cada linea devuelta."""
        venta = self.repo_venta.obtener_completa(datos.venta_id)
        if venta is None:
            raise RecursoNoEncontradoError("Venta", datos.venta_id)

        if not venta.admite_devolucion:
            raise DevolucionInvalidaError(
                f"La venta {venta.codigo} no admite devoluciones "
                f"(estado: {venta.estado.etiqueta})."
            )

        lineas = self._validar_lineas(venta, datos)

        try:
            devolucion = Devolucion(
                codigo=self._generar_codigo(),
                venta_id=venta.id,
                usuario_id=usuario.id,
                motivo=datos.motivo,
                total_devuelto=CERO,
            )
            self.repo.agregar(devolucion)

            total_devuelto = CERO
            ids_variantes = [detalle.variante_id for detalle, _ in lineas]
            variantes = self.repo_variante.obtener_para_actualizar(ids_variantes)

            for detalle_venta, cantidad in lineas:
                variante = variantes.get(detalle_venta.variante_id)
                if variante is None:
                    raise RecursoNoEncontradoError("Variante", detalle_venta.variante_id)

                # Se devuelve el precio efectivamente cobrado por unidad,
                # es decir, ya con el descuento de la linea aplicado.
                precio_unitario = redondear(detalle_venta.precio_unitario_neto)
                total_linea = redondear(precio_unitario * Decimal(cantidad))
                total_devuelto += total_linea

                self.repo.agregar_detalle(
                    DetalleDevolucion(
                        devolucion_id=devolucion.id,
                        detalle_venta_id=detalle_venta.id,
                        variante_id=variante.id,
                        cantidad=cantidad,
                        precio_unitario=precio_unitario,
                        total_linea=total_linea,
                    )
                )

                # Se marca la linea original y se repone el inventario.
                detalle_venta.cantidad_devuelta += cantidad

                self.servicio_inventario.registrar_entrada(
                    variante=variante,
                    cantidad=cantidad,
                    tipo=TipoMovimiento.DEVOLUCION,
                    usuario_id=usuario.id,
                    motivo=f"Devolucion {devolucion.codigo} de la venta {venta.codigo}",
                    referencia_tipo=TipoReferencia.DEVOLUCION,
                    referencia_id=devolucion.id,
                )

            devolucion.total_devuelto = redondear(total_devuelto)
            venta.estado = self._calcular_estado_venta(venta)

            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return self.repo.obtener_completa(devolucion.id)

    # ==================================================================
    # Consultas
    # ==================================================================
    def obtener(self, devolucion_id: int) -> Devolucion:
        devolucion = self.repo.obtener_completa(devolucion_id)
        if devolucion is None:
            raise RecursoNoEncontradoError("Devolución", devolucion_id)
        return devolucion

    def listar(self, *, pagina: int = 1, tamano: int = 20) -> tuple[list[Devolucion], int]:
        offset = (max(1, pagina) - 1) * tamano
        return self.repo.listar(offset=offset, limite=tamano)

    def listar_por_venta(self, venta_id: int) -> list[Devolucion]:
        return self.repo.listar_por_venta(venta_id)

    # ==================================================================
    # Reglas internas
    # ==================================================================
    def _validar_lineas(self, venta: Venta, datos: DevolucionCrear) -> list[tuple]:
        """Comprueba que cada linea pertenezca a la venta y sea devolvible."""
        detalles_por_id = {detalle.id: detalle for detalle in venta.detalles}
        lineas: list[tuple] = []

        for item in datos.items:
            detalle = detalles_por_id.get(item.detalle_venta_id)

            if detalle is None:
                raise DevolucionInvalidaError(
                    f"La linea {item.detalle_venta_id} no pertenece a la venta {venta.codigo}."
                )

            if item.cantidad > detalle.cantidad_devolvible:
                raise DevolucionInvalidaError(
                    f"De {detalle.descripcion} solo quedan "
                    f"{detalle.cantidad_devolvible} unidad(es) por devolver, "
                    f"y se solicitaron {item.cantidad}."
                )

            lineas.append((detalle, item.cantidad))

        if not lineas:
            raise DevolucionInvalidaError("No se indicó ninguna línea a devolver.")

        return lineas

    def _calcular_estado_venta(self, venta: Venta) -> EstadoVenta:
        """La venta pasa a DEVUELTA solo si no queda nada por devolver."""
        if all(detalle.totalmente_devuelto for detalle in venta.detalles):
            return EstadoVenta.DEVUELTA
        return EstadoVenta.DEVUELTA_PARCIAL

    def _generar_codigo(self) -> str:
        numero = self.repo.siguiente_numero()

        for intento in range(numero, numero + 1000):
            codigo = generar_correlativo(config.serie_devolucion, intento)
            if not self.repo.existe(codigo=codigo):
                return codigo

        raise ReglaNegocioError("No se pudo generar un correlativo libre para la devolución.")
