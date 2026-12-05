"""Servicio de variantes: talla, color, SKU, precio y stock inicial."""

from sqlalchemy.orm import Session

from app.exceptions import (
    RecursoNoEncontradoError,
    ReglaNegocioError,
    ValorDuplicadoError,
)
from app.models.enums import TipoMovimiento
from app.models.usuario import Usuario
from app.models.variante import Variante
from app.repositories.repo_producto import RepositorioProducto
from app.repositories.repo_variante import RepositorioVariante
from app.schemas.variante import VarianteActualizar, VarianteCrear
from app.services.servicio_inventario import ServicioInventario
from app.utils.sku import generar_sku


class ServicioVariante:
    def __init__(self, db: Session):
        self.db = db
        self.repo = RepositorioVariante(db)
        self.repo_producto = RepositorioProducto(db)
        self.servicio_inventario = ServicioInventario(db)

    # ------------------------------------------------------------------
    # Lecturas
    # ------------------------------------------------------------------
    def obtener(self, variante_id: int) -> Variante:
        variante = self.repo.obtener(variante_id)
        if variante is None:
            raise RecursoNoEncontradoError("Variante", variante_id)
        return variante

    def obtener_por_sku(self, sku: str) -> Variante:
        variante = self.repo.obtener_por_sku(sku)
        if variante is None:
            raise RecursoNoEncontradoError("Variante", sku)
        return variante

    def listar_por_producto(self, producto_id: int) -> list[Variante]:
        return self.repo.listar_por_producto(producto_id)

    def buscar(self, texto: str, limite: int = 20) -> list[Variante]:
        """Busqueda rapida para el punto de venta."""
        if not texto or len(texto.strip()) < 2:
            return []
        return self.repo.buscar(texto, limite=limite)

    # ------------------------------------------------------------------
    # Escrituras
    # ------------------------------------------------------------------
    def crear(self, datos: VarianteCrear, usuario: Usuario | None = None) -> Variante:
        """Crea la variante y, si trae stock inicial, registra su movimiento."""
        producto = self.repo_producto.obtener(datos.producto_id)
        if producto is None:
            raise RecursoNoEncontradoError("Producto", datos.producto_id)

        if self.repo.combinacion_en_uso(datos.producto_id, datos.talla, datos.color):
            raise ReglaNegocioError(
                f"El producto ya tiene una variante en talla "
                f"{datos.talla.value} y color {datos.color}."
            )

        sku = self._resolver_sku(datos, producto.nombre)

        variante = Variante(
            producto_id=datos.producto_id,
            talla=datos.talla,
            color=datos.color,
            sku=sku,
            stock=0,  # el stock entra siempre por un movimiento, nunca a mano
            precio=datos.precio,
            stock_minimo=datos.stock_minimo,
            activo=datos.activo,
        )

        try:
            self.repo.agregar(variante)

            if datos.stock_inicial > 0:
                self.servicio_inventario.registrar_entrada(
                    variante=variante,
                    cantidad=datos.stock_inicial,
                    tipo=TipoMovimiento.INICIAL,
                    usuario_id=usuario.id if usuario else None,
                    motivo="Carga de stock inicial al crear la variante",
                )

            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return variante

    def actualizar(self, variante_id: int, datos: VarianteActualizar) -> Variante:
        """Actualiza los atributos comerciales. El stock nunca se edita aqui."""
        variante = self.obtener(variante_id)
        cambios = datos.model_dump(exclude_unset=True, exclude_none=True)

        nueva_talla = cambios.get("talla", variante.talla)
        nuevo_color = cambios.get("color", variante.color)

        if nueva_talla != variante.talla or nuevo_color != variante.color:
            if self.repo.combinacion_en_uso(
                variante.producto_id, nueva_talla, nuevo_color, excluir_id=variante.id
            ):
                raise ReglaNegocioError(
                    "Ya existe otra variante con esa combinacion de talla y color."
                )

        try:
            self.repo.actualizar(variante, cambios)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return variante

    def desactivar(self, variante_id: int) -> Variante:
        return self.actualizar(variante_id, VarianteActualizar(activo=False))

    def eliminar(self, variante_id: int) -> None:
        """Borrado fisico. Bloqueado si la variante ya se vendio alguna vez."""
        variante = self.obtener(variante_id)

        if self.repo.tiene_ventas(variante_id):
            self.desactivar(variante_id)
            raise ReglaNegocioError(
                "La variante tiene ventas asociadas y no puede eliminarse. "
                "Se desactivo en su lugar."
            )

        try:
            self.repo.eliminar(variante)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    # ------------------------------------------------------------------
    # Reglas internas
    # ------------------------------------------------------------------
    def _resolver_sku(self, datos: VarianteCrear, nombre_producto: str) -> str:
        """Usa el SKU enviado o genera uno libre a partir del producto."""
        if datos.sku:
            if self.repo.sku_en_uso(datos.sku):
                raise ValorDuplicadoError("SKU", datos.sku)
            return datos.sku

        secuencia = self.repo.siguiente_secuencia(datos.producto_id)
        for intento in range(secuencia, secuencia + 100):
            candidato = generar_sku(nombre_producto, datos.talla.value, datos.color, intento)
            if not self.repo.sku_en_uso(candidato):
                return candidato

        raise ReglaNegocioError(
            "No se pudo generar un SKU libre para la variante. Indique uno manualmente."
        )
