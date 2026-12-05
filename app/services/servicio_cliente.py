"""Servicio de clientes."""

from sqlalchemy.orm import Session

from app.exceptions import RecursoNoEncontradoError, ReglaNegocioError, ValorDuplicadoError
from app.models.cliente import Cliente
from app.repositories.repo_cliente import RepositorioCliente
from app.schemas.cliente import ClienteActualizar, ClienteCrear


class ServicioCliente:
    def __init__(self, db: Session):
        self.db = db
        self.repo = RepositorioCliente(db)

    def obtener(self, cliente_id: int) -> Cliente:
        cliente = self.repo.obtener(cliente_id)
        if cliente is None:
            raise RecursoNoEncontradoError("Cliente", cliente_id)
        return cliente

    def buscar(
        self, texto: str | None = None, *, pagina: int = 1, tamano: int = 20
    ) -> tuple[list[Cliente], int]:
        offset = (max(1, pagina) - 1) * tamano
        return self.repo.buscar(texto, offset=offset, limite=tamano)

    def crear(self, datos: ClienteCrear) -> Cliente:
        if datos.numero_documento and self.repo.documento_en_uso(datos.numero_documento):
            raise ValorDuplicadoError("número de documento", datos.numero_documento)

        cliente = Cliente(
            tipo_documento=datos.tipo_documento,
            numero_documento=datos.numero_documento,
            nombre_completo=datos.nombre_completo,
            email=str(datos.email) if datos.email else None,
            telefono=datos.telefono,
            direccion=datos.direccion,
            activo=datos.activo,
        )

        try:
            self.repo.agregar(cliente)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return cliente

    def actualizar(self, cliente_id: int, datos: ClienteActualizar) -> Cliente:
        cliente = self.obtener(cliente_id)
        cambios = datos.model_dump(exclude_unset=True, exclude_none=True)

        nuevo_documento = cambios.get("numero_documento")
        if nuevo_documento and self.repo.documento_en_uso(
            nuevo_documento, excluir_id=cliente.id
        ):
            raise ValorDuplicadoError("número de documento", nuevo_documento)

        if "email" in cambios and cambios["email"]:
            cambios["email"] = str(cambios["email"])

        try:
            self.repo.actualizar(cliente, cambios)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return cliente

    def desactivar(self, cliente_id: int) -> Cliente:
        return self.actualizar(cliente_id, ClienteActualizar(activo=False))

    def eliminar(self, cliente_id: int) -> None:
        """Borrado fisico. Bloqueado si el cliente tiene ventas registradas."""
        cliente = self.obtener(cliente_id)

        if cliente.ventas:
            self.desactivar(cliente_id)
            raise ReglaNegocioError(
                "El cliente tiene ventas registradas y no puede eliminarse. "
                "Se desactivo en su lugar."
            )

        try:
            self.repo.eliminar(cliente)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
