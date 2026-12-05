"""Servicio de reportes gerenciales."""

from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.enums import etiqueta_talla
from app.repositories.repo_reporte import RepositorioReporte
from app.repositories.repo_variante import RepositorioVariante
from app.schemas.reporte import (
    FiltrosReporteVentas,
    ProductoMasVendido,
    ResumenGeneral,
    StockCritico,
    VentasPorFecha,
)
from app.utils.dinero import CERO, redondear


class ServicioReporte:
    def __init__(self, db: Session):
        self.db = db
        self.repo = RepositorioReporte(db)
        self.repo_variante = RepositorioVariante(db)

    # ------------------------------------------------------------------
    # Reporte 1: ventas por fecha
    # ------------------------------------------------------------------
    def ventas_por_fecha(self, filtros: FiltrosReporteVentas) -> list[VentasPorFecha]:
        filas = self.repo.ventas_por_fecha(
            desde=filtros.desde,
            hasta=filtros.hasta,
            agrupacion=filtros.agrupacion,
            usuario_id=filtros.usuario_id,
        )

        return [
            VentasPorFecha(
                periodo=str(periodo),
                cantidad_ventas=int(cantidad or 0),
                articulos=int(articulos or 0),
                total=redondear(total or 0),
            )
            for periodo, cantidad, articulos, total in filas
        ]

    def total_periodo(self, filas: list[VentasPorFecha]) -> Decimal:
        """Suma de la facturacion del periodo consultado."""
        return redondear(sum((fila.total for fila in filas), CERO))

    # ------------------------------------------------------------------
    # Reporte 2: productos mas vendidos
    # ------------------------------------------------------------------
    def productos_mas_vendidos(
        self,
        desde: date | None = None,
        hasta: date | None = None,
        limite: int = 10,
    ) -> list[ProductoMasVendido]:
        filas = self.repo.productos_mas_vendidos(desde=desde, hasta=hasta, limite=limite)

        return [
            ProductoMasVendido(
                variante_id=variante_id,
                sku=sku,
                producto=producto,
                talla=talla.replace("T_", ""),
                color=color,
                unidades_vendidas=int(unidades or 0),
                total_facturado=redondear(total or 0),
            )
            for variante_id, sku, producto, talla, color, unidades, total in filas
        ]

    # ------------------------------------------------------------------
    # Reporte 3: stock critico
    # ------------------------------------------------------------------
    def stock_critico(self, limite: int | None = None) -> list[StockCritico]:
        filas = self.repo.stock_critico(limite=limite)

        return [
            StockCritico(
                variante_id=variante.id,
                sku=variante.sku,
                producto=producto.nombre,
                categoria=producto.categoria.nombre if producto.categoria else "Sin categoría",
                talla=etiqueta_talla(variante.talla),
                color=variante.color,
                stock=variante.stock,
                stock_minimo=variante.stock_minimo,
                precio=variante.precio,
            )
            for variante, producto in filas
        ]

    # ------------------------------------------------------------------
    # Panel principal
    # ------------------------------------------------------------------
    def resumen_general(
        self, desde: date | None = None, hasta: date | None = None
    ) -> ResumenGeneral:
        cantidad, total, igv, articulos = self.repo.resumen_ventas(desde, hasta)
        devoluciones, total_devuelto = self.repo.resumen_devoluciones(desde, hasta)

        ticket_promedio = redondear(Decimal(total) / cantidad) if cantidad else CERO

        return ResumenGeneral(
            total_ventas=cantidad,
            total_facturado=redondear(total),
            total_igv=redondear(igv),
            ticket_promedio=ticket_promedio,
            articulos_vendidos=articulos,
            total_devoluciones=devoluciones,
            total_devuelto=redondear(total_devuelto),
            productos_activos=self.repo.contar_productos_activos(),
            variantes_criticas=self.repo_variante.contar_stock_critico(),
            valor_inventario=redondear(self.repo_variante.valor_inventario()),
        )

    def ventas_por_metodo_pago(
        self, desde: date | None = None, hasta: date | None = None
    ) -> list[dict]:
        return [
            {
                "metodo": metodo.etiqueta,
                "cantidad": int(cantidad or 0),
                "total": redondear(total or 0),
            }
            for metodo, cantidad, total in self.repo.ventas_por_metodo_pago(desde, hasta)
        ]

    def ventas_por_categoria(
        self, desde: date | None = None, hasta: date | None = None, limite: int = 10
    ) -> list[dict]:
        return [
            {
                "categoria": categoria,
                "unidades": int(unidades or 0),
                "total": redondear(total or 0),
            }
            for categoria, unidades, total in self.repo.ventas_por_categoria(
                desde, hasta, limite
            )
        ]
