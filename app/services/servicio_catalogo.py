"""Servicio de catalogo: busqueda, filtros y paginacion."""

from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.categoria import Categoria
from app.models.enums import Genero, Talla
from app.models.producto import Producto
from app.repositories.repo_categoria import RepositorioCategoria
from app.repositories.repo_producto import RepositorioProducto
from app.schemas.producto import FiltrosCatalogo
from app.utils.paginacion import MetadatosPagina


@dataclass
class FichaCatalogo:
    """Producto tal como se pinta en la grilla, con sus datos agregados."""

    producto: Producto
    precio_minimo: Decimal | None
    precio_maximo: Decimal | None
    stock_total: int

    @property
    def tiene_stock(self) -> bool:
        return self.stock_total > 0

    @property
    def rango_precio(self) -> bool:
        """Indica si hay que mostrar 'desde X hasta Y' en vez de un precio unico."""
        return (
            self.precio_minimo is not None
            and self.precio_maximo is not None
            and self.precio_minimo != self.precio_maximo
        )


@dataclass
class ResultadoCatalogo:
    """Respuesta completa del catalogo: fichas, paginacion y opciones de filtro."""

    fichas: list[FichaCatalogo] = field(default_factory=list)
    paginacion: MetadatosPagina | None = None
    categorias: list[Categoria] = field(default_factory=list)
    tallas: list[Talla] = field(default_factory=list)
    colores: list[str] = field(default_factory=list)
    generos: list[Genero] = field(default_factory=list)
    precio_min_global: Decimal | None = None
    precio_max_global: Decimal | None = None


# Orden natural de las tallas para los desplegables (por letra y luego numericas).
ORDEN_TALLAS = {talla: indice for indice, talla in enumerate(Talla)}


class ServicioCatalogo:
    def __init__(self, db: Session):
        self.db = db
        self.repo = RepositorioProducto(db)
        self.repo_categoria = RepositorioCategoria(db)

    def buscar(self, filtros: FiltrosCatalogo) -> ResultadoCatalogo:
        """Ejecuta la busqueda y arma todo lo que la vista necesita."""
        filas, total = self.repo.buscar_catalogo(filtros)

        fichas = [
            FichaCatalogo(
                producto=producto,
                precio_minimo=precio_min,
                precio_maximo=precio_max,
                stock_total=int(stock or 0),
            )
            for producto, precio_min, precio_max, stock in filas
        ]

        precio_min_global, precio_max_global = self.repo.rango_precios()

        return ResultadoCatalogo(
            fichas=fichas,
            paginacion=MetadatosPagina(
                pagina=filtros.pagina, tamano=filtros.tamano, total=total
            ),
            categorias=self.repo_categoria.listar_todas(solo_activas=True),
            tallas=self._tallas_ordenadas(),
            colores=self.repo.colores_disponibles(),
            generos=list(Genero),
            precio_min_global=precio_min_global,
            precio_max_global=precio_max_global,
        )

    def obtener_detalle(self, slug: str) -> Producto | None:
        """Ficha completa de un producto por su slug."""
        return self.repo.obtener_por_slug(slug)

    def relacionados(self, producto: Producto, limite: int = 4) -> list[FichaCatalogo]:
        """Otros productos activos de la misma categoria."""
        filtros = FiltrosCatalogo(
            categoria_id=producto.categoria_id,
            tamano=limite + 1,
            orden="relevancia",
        )
        resultado = self.buscar(filtros)
        return [ficha for ficha in resultado.fichas if ficha.producto.id != producto.id][:limite]

    def _tallas_ordenadas(self) -> list[Talla]:
        disponibles = self.repo.tallas_disponibles()
        return sorted(disponibles, key=lambda talla: ORDEN_TALLAS.get(talla, 999))
