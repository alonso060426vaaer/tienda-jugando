"""Enumeraciones del dominio.

Se almacenan como texto en la base de datos (nativo en PostgreSQL,
VARCHAR con CHECK en SQLite) para que los reportes sean legibles.
"""

from enum import Enum


class EnumTexto(str, Enum):
    """Enum de texto con una etiqueta legible para la interfaz."""

    @property
    def etiqueta(self) -> str:
        return ETIQUETAS.get(self, self.value.replace("_", " ").title())


class RolUsuario(EnumTexto):
    ADMIN = "ADMIN"
    VENDEDOR = "VENDEDOR"


class Genero(EnumTexto):
    HOMBRE = "HOMBRE"
    MUJER = "MUJER"
    UNISEX = "UNISEX"
    NINO = "NINO"


class Talla(EnumTexto):
    # Tallas por letra
    XS = "XS"
    S = "S"
    M = "M"
    L = "L"
    XL = "XL"
    XXL = "XXL"
    # Tallas numericas (pantalones)
    T_26 = "T_26"
    T_28 = "T_28"
    T_30 = "T_30"
    T_32 = "T_32"
    T_34 = "T_34"
    T_36 = "T_36"
    T_38 = "T_38"
    T_40 = "T_40"
    # Sin talla (accesorios)
    UNICA = "UNICA"


class TipoDocumento(EnumTexto):
    DNI = "DNI"
    RUC = "RUC"
    CE = "CE"
    SIN_DOCUMENTO = "SIN_DOCUMENTO"


class MetodoPago(EnumTexto):
    EFECTIVO = "EFECTIVO"
    TARJETA = "TARJETA"
    TRANSFERENCIA = "TRANSFERENCIA"
    YAPE = "YAPE"


class EstadoVenta(EnumTexto):
    COMPLETADA = "COMPLETADA"
    ANULADA = "ANULADA"
    DEVUELTA_PARCIAL = "DEVUELTA_PARCIAL"
    DEVUELTA = "DEVUELTA"


class TipoMovimiento(EnumTexto):
    INICIAL = "INICIAL"
    COMPRA = "COMPRA"
    VENTA = "VENTA"
    DEVOLUCION = "DEVOLUCION"
    AJUSTE = "AJUSTE"
    ANULACION = "ANULACION"

    @property
    def es_entrada(self) -> bool:
        """Indica si el tipo de movimiento suma stock por naturaleza."""
        return self in {
            TipoMovimiento.INICIAL,
            TipoMovimiento.COMPRA,
            TipoMovimiento.DEVOLUCION,
            TipoMovimiento.ANULACION,
        }


class EstadoCarrito(EnumTexto):
    ABIERTO = "ABIERTO"
    CONVERTIDO = "CONVERTIDO"
    ABANDONADO = "ABANDONADO"


class TipoReferencia(EnumTexto):
    """A que documento apunta un movimiento de inventario."""

    VENTA = "VENTA"
    DEVOLUCION = "DEVOLUCION"
    MANUAL = "MANUAL"


ETIQUETAS: dict[EnumTexto, str] = {
    RolUsuario.ADMIN: "Administrador",
    RolUsuario.VENDEDOR: "Vendedor",
    Genero.HOMBRE: "Hombre",
    Genero.MUJER: "Mujer",
    Genero.UNISEX: "Unisex",
    Genero.NINO: "Niño",
    TipoDocumento.DNI: "DNI",
    TipoDocumento.RUC: "RUC",
    TipoDocumento.CE: "Carné de extranjería",
    TipoDocumento.SIN_DOCUMENTO: "Sin documento",
    MetodoPago.EFECTIVO: "Efectivo",
    MetodoPago.TARJETA: "Tarjeta",
    MetodoPago.TRANSFERENCIA: "Transferencia",
    MetodoPago.YAPE: "Yape / Plin",
    EstadoVenta.COMPLETADA: "Completada",
    EstadoVenta.ANULADA: "Anulada",
    EstadoVenta.DEVUELTA_PARCIAL: "Devuelta parcialmente",
    EstadoVenta.DEVUELTA: "Devuelta",
    TipoMovimiento.INICIAL: "Stock inicial",
    TipoMovimiento.COMPRA: "Ingreso por compra",
    TipoMovimiento.VENTA: "Salida por venta",
    TipoMovimiento.DEVOLUCION: "Ingreso por devolución",
    TipoMovimiento.AJUSTE: "Ajuste de inventario",
    TipoMovimiento.ANULACION: "Reposición por anulación",
    EstadoCarrito.ABIERTO: "Abierto",
    EstadoCarrito.CONVERTIDO: "Convertido en venta",
    EstadoCarrito.ABANDONADO: "Abandonado",
}


def etiqueta_talla(talla: Talla) -> str:
    """Muestra las tallas numericas sin el prefijo tecnico T_."""
    return talla.value.replace("T_", "")
