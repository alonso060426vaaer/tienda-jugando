"""Punto unico de importacion de los esquemas Pydantic."""

from app.schemas.auth import CambioPassword, SolicitudLogin, UsuarioSesion
from app.schemas.carrito import (
    CarritoLeer,
    ItemCarritoActualizar,
    ItemCarritoAgregar,
    ItemCarritoLeer,
    ResumenCarrito,
)
from app.schemas.categoria import (
    CategoriaActualizar,
    CategoriaCrear,
    CategoriaLeer,
    CategoriaResumen,
)
from app.schemas.cliente import (
    ClienteActualizar,
    ClienteCrear,
    ClienteLeer,
    ClienteResumen,
)
from app.schemas.common import (
    EsquemaBase,
    Pagina,
    ParametrosPaginacion,
    RespuestaError,
    RespuestaMensaje,
)
from app.schemas.devolucion import (
    DetalleDevolucionLeer,
    DevolucionCrear,
    DevolucionDetalle,
    DevolucionLeer,
    ItemDevolucion,
)
from app.schemas.inventario import (
    AjusteStock,
    FiltrosMovimiento,
    IngresoStock,
    MovimientoLeer,
)
from app.schemas.producto import (
    FiltrosCatalogo,
    ProductoActualizar,
    ProductoCatalogo,
    ProductoCrear,
    ProductoDetalle,
    ProductoLeer,
)
from app.schemas.reporte import (
    FiltrosReporteVentas,
    ProductoMasVendido,
    RangoFechas,
    ResumenGeneral,
    StockCritico,
    VentasPorFecha,
)
from app.schemas.usuario import UsuarioActualizar, UsuarioCrear, UsuarioLeer
from app.schemas.variante import (
    VarianteActualizar,
    VarianteCrear,
    VarianteLeer,
    VarianteResumen,
)
from app.schemas.venta import (
    AnulacionVenta,
    DetalleVentaLeer,
    FiltrosVenta,
    VentaConfirmar,
    VentaDetalle,
    VentaLeer,
    VentaResumen,
)

__all__ = [name for name in dir() if not name.startswith("_")]
