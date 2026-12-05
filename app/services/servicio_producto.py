"""Servicio de productos, incluida la carga de imagenes."""

from sqlalchemy.orm import Session

from app.exceptions import ProductoConVentasError, RecursoNoEncontradoError
from app.models.producto import Producto
from app.repositories.repo_categoria import RepositorioCategoria
from app.repositories.repo_producto import RepositorioProducto
from app.repositories.repo_variante import RepositorioVariante
from app.schemas.producto import ProductoActualizar, ProductoCrear
from app.utils.imagenes import eliminar_imagen, guardar_imagen
from app.utils.texto import generar_slug


class ServicioProducto:
    def __init__(self, db: Session):
        self.db = db
        self.repo = RepositorioProducto(db)
        self.repo_categoria = RepositorioCategoria(db)
        self.repo_variante = RepositorioVariante(db)

    # ------------------------------------------------------------------
    # Lecturas
    # ------------------------------------------------------------------
    def obtener(self, producto_id: int) -> Producto:
        producto = self.repo.obtener_con_variantes(producto_id)
        if producto is None:
            raise RecursoNoEncontradoError("Producto", producto_id)
        return producto

    def obtener_por_slug(self, slug: str) -> Producto:
        producto = self.repo.obtener_por_slug(slug)
        if producto is None:
            raise RecursoNoEncontradoError("Producto", slug)
        return producto

    def listar(self, *, solo_activos: bool = False) -> list[Producto]:
        criterios = {"activo": True} if solo_activos else {}
        return self.repo.listar(orden=Producto.nombre, **criterios)

    # ------------------------------------------------------------------
    # Escrituras
    # ------------------------------------------------------------------
    def crear(
        self,
        datos: ProductoCrear,
        *,
        imagen_bytes: bytes | None = None,
        imagen_nombre: str | None = None,
    ) -> Producto:
        self._validar_categoria(datos.categoria_id)

        slug = self._slug_unico(datos.nombre)
        ruta_imagen = None
        if imagen_bytes and imagen_nombre:
            ruta_imagen = guardar_imagen(imagen_bytes, imagen_nombre, slug)

        producto = Producto(
            categoria_id=datos.categoria_id,
            nombre=datos.nombre,
            slug=slug,
            descripcion=datos.descripcion,
            marca=datos.marca,
            genero=datos.genero,
            imagen=ruta_imagen,
            activo=datos.activo,
        )

        try:
            self.repo.agregar(producto)
            self.db.commit()
        except Exception:
            self.db.rollback()
            # Si la insercion falla, la imagen guardada quedaria huerfana.
            eliminar_imagen(ruta_imagen)
            raise

        return producto

    def actualizar(
        self,
        producto_id: int,
        datos: ProductoActualizar,
        *,
        imagen_bytes: bytes | None = None,
        imagen_nombre: str | None = None,
    ) -> Producto:
        producto = self.obtener(producto_id)
        cambios = datos.model_dump(exclude_unset=True, exclude_none=True)

        if "categoria_id" in cambios:
            self._validar_categoria(cambios["categoria_id"])

        nuevo_nombre = cambios.get("nombre")
        if nuevo_nombre and nuevo_nombre != producto.nombre:
            cambios["slug"] = self._slug_unico(nuevo_nombre, excluir_id=producto.id)

        imagen_anterior = producto.imagen
        imagen_nueva = None
        if imagen_bytes and imagen_nombre:
            imagen_nueva = guardar_imagen(
                imagen_bytes, imagen_nombre, cambios.get("slug", producto.slug)
            )
            cambios["imagen"] = imagen_nueva

        try:
            self.repo.actualizar(producto, cambios)
            self.db.commit()
        except Exception:
            self.db.rollback()
            eliminar_imagen(imagen_nueva)
            raise

        # La imagen anterior solo se borra cuando el cambio ya esta confirmado.
        if imagen_nueva and imagen_anterior:
            eliminar_imagen(imagen_anterior)

        return producto

    def desactivar(self, producto_id: int) -> Producto:
        """Borrado logico. Es la via valida para retirar un producto con historico."""
        return self.actualizar(producto_id, ProductoActualizar(activo=False))

    def reactivar(self, producto_id: int) -> Producto:
        return self.actualizar(producto_id, ProductoActualizar(activo=True))

    def eliminar(self, producto_id: int) -> None:
        """Borrado fisico.

        Regla dura: si el producto tiene ventas asociadas nunca se borra,
        se desactiva. Asi el historico de comprobantes nunca se rompe.
        """
        producto = self.obtener(producto_id)

        if self.repo.tiene_ventas(producto_id):
            self.desactivar(producto_id)
            raise ProductoConVentasError()

        imagen = producto.imagen
        try:
            # Las variantes caen en cascada junto con sus movimientos.
            self.repo.eliminar(producto)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        eliminar_imagen(imagen)

    def quitar_imagen(self, producto_id: int) -> Producto:
        producto = self.obtener(producto_id)
        imagen = producto.imagen
        if not imagen:
            return producto

        try:
            producto.imagen = None
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        eliminar_imagen(imagen)
        return producto

    # ------------------------------------------------------------------
    # Reglas internas
    # ------------------------------------------------------------------
    def _validar_categoria(self, categoria_id: int) -> None:
        if self.repo_categoria.obtener(categoria_id) is None:
            raise RecursoNoEncontradoError("Categoría", categoria_id)

    def _slug_unico(self, nombre: str, *, excluir_id: int | None = None) -> str:
        base = generar_slug(nombre)
        candidato = base
        sufijo = 2

        while self.repo.slug_en_uso(candidato, excluir_id=excluir_id):
            candidato = f"{base}-{sufijo}"
            sufijo += 1

        return candidato
