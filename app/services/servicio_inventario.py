"""Servicio de inventario: unico punto que modifica el stock.

Invariante del sistema: ningun otro servicio toca variantes.stock.
Toda entrada o salida pasa por aqui y deja su rastro en
movimientos_inventario, dentro de la misma transaccion. Si no hay
movimiento registrado, no hubo cambio de stock.

Los metodos "registrar_*" NO hacen commit: se ejecutan dentro de la
transaccion del servicio que los invoca (venta, devolucion). Los metodos
publicos "ingresar_stock" y "ajustar_stock" si cierran su transaccion.
"""

from sqlalchemy.orm import Session

from app.exceptions import RecursoNoEncontradoError, StockInsuficienteError
from app.models.enums import TipoMovimiento, TipoReferencia
from app.models.movimiento_inventario import MovimientoInventario
from app.models.usuario import Usuario
from app.models.variante import Variante
from app.repositories.repo_inventario import RepositorioInventario
from app.repositories.repo_variante import RepositorioVariante
from app.schemas.inventario import AjusteStock, FiltrosMovimiento, IngresoStock


class ServicioInventario:
    def __init__(self, db: Session):
        self.db = db
        self.repo = RepositorioInventario(db)
        self.repo_variante = RepositorioVariante(db)

    # ------------------------------------------------------------------
    # Nucleo: aplicar un movimiento
    # ------------------------------------------------------------------
    def registrar_movimiento(
        self,
        *,
        variante: Variante,
        tipo: TipoMovimiento,
        cantidad: int,
        usuario_id: int | None = None,
        motivo: str | None = None,
        referencia_tipo: TipoReferencia = TipoReferencia.MANUAL,
        referencia_id: int | None = None,
    ) -> MovimientoInventario:
        """Aplica un cambio de stock con signo y deja constancia.

        cantidad positiva  -> entrada al almacen
        cantidad negativa  -> salida del almacen

        No hace commit: la transaccion la cierra quien lo llama.
        """
        if cantidad == 0:
            raise ValueError("Un movimiento de inventario no puede ser de cantidad cero")

        stock_anterior = variante.stock
        stock_nuevo = stock_anterior + cantidad

        # Regla dura: el stock jamas queda negativo.
        if stock_nuevo < 0:
            raise StockInsuficienteError(
                sku=variante.sku,
                solicitado=abs(cantidad),
                disponible=stock_anterior,
            )

        variante.stock = stock_nuevo

        movimiento = MovimientoInventario(
            variante_id=variante.id,
            tipo=tipo,
            cantidad=cantidad,
            stock_anterior=stock_anterior,
            stock_nuevo=stock_nuevo,
            referencia_tipo=referencia_tipo,
            referencia_id=referencia_id,
            usuario_id=usuario_id,
            motivo=motivo,
        )
        self.db.add(movimiento)
        self.db.flush()
        return movimiento

    def registrar_entrada(
        self,
        *,
        variante: Variante,
        cantidad: int,
        tipo: TipoMovimiento = TipoMovimiento.COMPRA,
        usuario_id: int | None = None,
        motivo: str | None = None,
        referencia_tipo: TipoReferencia = TipoReferencia.MANUAL,
        referencia_id: int | None = None,
    ) -> MovimientoInventario:
        """Suma stock. La cantidad se recibe siempre en positivo."""
        return self.registrar_movimiento(
            variante=variante,
            tipo=tipo,
            cantidad=abs(cantidad),
            usuario_id=usuario_id,
            motivo=motivo,
            referencia_tipo=referencia_tipo,
            referencia_id=referencia_id,
        )

    def registrar_salida(
        self,
        *,
        variante: Variante,
        cantidad: int,
        tipo: TipoMovimiento = TipoMovimiento.VENTA,
        usuario_id: int | None = None,
        motivo: str | None = None,
        referencia_tipo: TipoReferencia = TipoReferencia.MANUAL,
        referencia_id: int | None = None,
    ) -> MovimientoInventario:
        """Resta stock. La cantidad se recibe en positivo y se aplica en negativo."""
        return self.registrar_movimiento(
            variante=variante,
            tipo=tipo,
            cantidad=-abs(cantidad),
            usuario_id=usuario_id,
            motivo=motivo,
            referencia_tipo=referencia_tipo,
            referencia_id=referencia_id,
        )

    # ------------------------------------------------------------------
    # Operaciones publicas (cierran su propia transaccion)
    # ------------------------------------------------------------------
    def ingresar_stock(self, datos: IngresoStock, usuario: Usuario) -> MovimientoInventario:
        """Entrada manual de mercaderia: compra o carga de stock inicial."""
        variante = self.repo_variante.obtener(datos.variante_id)
        if variante is None:
            raise RecursoNoEncontradoError("Variante", datos.variante_id)

        try:
            movimiento = self.registrar_entrada(
                variante=variante,
                cantidad=datos.cantidad,
                tipo=datos.tipo,
                usuario_id=usuario.id,
                motivo=datos.motivo or "Ingreso manual de mercaderia",
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return movimiento

    def ajustar_stock(self, datos: AjusteStock, usuario: Usuario) -> MovimientoInventario | None:
        """Ajuste tras inventario fisico: se indica el stock realmente contado.

        Devuelve None si el conteo coincide con el sistema (no hay nada
        que registrar).
        """
        variante = self.repo_variante.obtener(datos.variante_id)
        if variante is None:
            raise RecursoNoEncontradoError("Variante", datos.variante_id)

        diferencia = datos.stock_real - variante.stock
        if diferencia == 0:
            return None

        try:
            movimiento = self.registrar_movimiento(
                variante=variante,
                tipo=TipoMovimiento.AJUSTE,
                cantidad=diferencia,
                usuario_id=usuario.id,
                motivo=datos.motivo,
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return movimiento

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------
    def listar_movimientos(self, filtros: FiltrosMovimiento) -> tuple[list, int]:
        return self.repo.buscar(filtros)

    def kardex_variante(self, variante_id: int, limite: int = 50) -> list[MovimientoInventario]:
        if self.repo_variante.obtener(variante_id) is None:
            raise RecursoNoEncontradoError("Variante", variante_id)
        return self.repo.listar_por_variante(variante_id, limite=limite)

    def listar_stock_critico(self, limite: int | None = None) -> list[Variante]:
        return self.repo_variante.listar_stock_critico(limite)
