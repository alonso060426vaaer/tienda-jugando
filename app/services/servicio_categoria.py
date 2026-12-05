"""Servicio de categorias."""

from sqlalchemy.orm import Session

from app.exceptions import (
    RecursoNoEncontradoError,
    ReglaNegocioError,
    ValorDuplicadoError,
)
from app.models.categoria import Categoria
from app.repositories.repo_categoria import RepositorioCategoria
from app.schemas.categoria import CategoriaActualizar, CategoriaCrear
from app.utils.texto import generar_slug


class ServicioCategoria:
    def __init__(self, db: Session):
        self.db = db
        self.repo = RepositorioCategoria(db)

    # ------------------------------------------------------------------
    # Lecturas
    # ------------------------------------------------------------------
    def listar(self, *, solo_activas: bool = True) -> list[Categoria]:
        return self.repo.listar_todas(solo_activas=solo_activas)

    def obtener(self, categoria_id: int) -> Categoria:
        categoria = self.repo.obtener(categoria_id)
        if categoria is None:
            raise RecursoNoEncontradoError("Categoría", categoria_id)
        return categoria

    def obtener_por_slug(self, slug: str) -> Categoria:
        categoria = self.repo.obtener_por_slug(slug)
        if categoria is None:
            raise RecursoNoEncontradoError("Categoría", slug)
        return categoria

    # ------------------------------------------------------------------
    # Escrituras
    # ------------------------------------------------------------------
    def crear(self, datos: CategoriaCrear) -> Categoria:
        if self.repo.obtener_por_nombre(datos.nombre):
            raise ValorDuplicadoError("nombre", datos.nombre)

        categoria = Categoria(
            nombre=datos.nombre,
            slug=self._slug_unico(datos.nombre),
            descripcion=datos.descripcion,
            activo=datos.activo,
        )

        try:
            self.repo.agregar(categoria)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return categoria

    def actualizar(self, categoria_id: int, datos: CategoriaActualizar) -> Categoria:
        categoria = self.obtener(categoria_id)
        cambios = datos.model_dump(exclude_unset=True, exclude_none=True)

        nuevo_nombre = cambios.get("nombre")
        if nuevo_nombre and nuevo_nombre.lower() != categoria.nombre.lower():
            existente = self.repo.obtener_por_nombre(nuevo_nombre)
            if existente and existente.id != categoria.id:
                raise ValorDuplicadoError("nombre", nuevo_nombre)
            cambios["slug"] = self._slug_unico(nuevo_nombre, excluir_id=categoria.id)

        try:
            self.repo.actualizar(categoria, cambios)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return categoria

    def desactivar(self, categoria_id: int) -> Categoria:
        """Borrado logico: la categoria desaparece del catalogo pero se conserva."""
        return self.actualizar(categoria_id, CategoriaActualizar(activo=False))

    def eliminar(self, categoria_id: int) -> None:
        """Borrado fisico. Solo si no cuelga ningun producto de ella."""
        categoria = self.obtener(categoria_id)

        total_productos = self.repo.contar_productos(categoria_id, solo_activos=False)
        if total_productos > 0:
            raise ReglaNegocioError(
                f"La categoría tiene {total_productos} producto(s) asociado(s). "
                "Desactivela en lugar de eliminarla."
            )

        try:
            self.repo.eliminar(categoria)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    # ------------------------------------------------------------------
    # Reglas internas
    # ------------------------------------------------------------------
    def _slug_unico(self, nombre: str, *, excluir_id: int | None = None) -> str:
        """Agrega un sufijo numerico si el slug base ya esta ocupado."""
        base = generar_slug(nombre)
        candidato = base
        sufijo = 2

        while self.repo.slug_en_uso(candidato, excluir_id=excluir_id):
            candidato = f"{base}-{sufijo}"
            sufijo += 1

        return candidato
