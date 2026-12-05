"""Acceso a datos de clientes."""

from sqlalchemy import func, or_, select

from app.models.cliente import Cliente
from app.repositories.base import RepositorioBase


class RepositorioCliente(RepositorioBase[Cliente]):
    modelo = Cliente

    def obtener_por_documento(self, numero: str) -> Cliente | None:
        if not numero:
            return None
        consulta = select(Cliente).where(Cliente.numero_documento == numero.strip())
        return self.db.execute(consulta).scalars().first()

    def documento_en_uso(self, numero: str, *, excluir_id: int | None = None) -> bool:
        if not numero:
            return False
        consulta = select(func.count()).select_from(Cliente).where(
            Cliente.numero_documento == numero.strip()
        )
        if excluir_id is not None:
            consulta = consulta.where(Cliente.id != excluir_id)
        return int(self.db.execute(consulta).scalar_one()) > 0

    def buscar(
        self,
        texto: str | None = None,
        *,
        solo_activos: bool = True,
        offset: int = 0,
        limite: int = 20,
    ) -> tuple[list[Cliente], int]:
        consulta = select(Cliente)
        if solo_activos:
            consulta = consulta.where(Cliente.activo.is_(True))
        if texto:
            patron = f"%{texto.strip().lower()}%"
            consulta = consulta.where(
                or_(
                    func.lower(Cliente.nombre_completo).like(patron),
                    func.lower(func.coalesce(Cliente.numero_documento, "")).like(patron),
                    func.lower(func.coalesce(Cliente.email, "")).like(patron),
                    func.coalesce(Cliente.telefono, "").like(patron),
                )
            )

        total = int(
            self.db.execute(
                select(func.count()).select_from(consulta.subquery())
            ).scalar_one()
        )

        consulta = consulta.order_by(Cliente.nombre_completo).offset(offset).limit(limite)
        return list(self.db.execute(consulta).scalars().all()), total
