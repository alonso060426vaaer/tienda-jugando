"""Excepciones propias del dominio.

Todas heredan de ErrorDominio, lo que permite que un unico manejador
centralizado (app/error_handlers.py) las traduzca a respuesta HTTP,
sea JSON (rutas /api) o HTML (vistas web).
"""


class ErrorDominio(Exception):
    """Excepcion base del dominio. Nunca se lanza directamente."""

    status_code: int = 400
    codigo: str = "error_dominio"
    mensaje: str = "Ocurrió un error en la operación."

    def __init__(self, mensaje: str | None = None, *, detalles: dict | None = None):
        self.mensaje = mensaje or self.mensaje
        self.detalles = detalles or {}
        super().__init__(self.mensaje)

    def a_dict(self) -> dict:
        return {"codigo": self.codigo, "mensaje": self.mensaje, "detalles": self.detalles}


# ----------------------------------------------------------------------
# Autenticacion y autorizacion
# ----------------------------------------------------------------------
class NoAutenticadoError(ErrorDominio):
    status_code = 401
    codigo = "no_autenticado"
    mensaje = "Debe iniciar sesión para continuar."


class CredencialesInvalidasError(ErrorDominio):
    status_code = 401
    codigo = "credenciales_invalidas"
    mensaje = "Usuario o contraseña incorrectos."


class UsuarioInactivoError(ErrorDominio):
    status_code = 403
    codigo = "usuario_inactivo"
    mensaje = "La cuenta está desactivada. Contacte al administrador."


class SinPermisosError(ErrorDominio):
    status_code = 403
    codigo = "sin_permisos"
    mensaje = "No tiene permisos para realizar esta acción."


# ----------------------------------------------------------------------
# Recursos
# ----------------------------------------------------------------------
class RecursoNoEncontradoError(ErrorDominio):
    status_code = 404
    codigo = "no_encontrado"
    mensaje = "El recurso solicitado no existe."

    def __init__(self, recurso: str = "Recurso", identificador=None):
        mensaje = f"{recurso} no encontrado."
        if identificador is not None:
            mensaje = f"{recurso} con identificador {identificador} no existe."
        super().__init__(mensaje, detalles={"recurso": recurso, "id": identificador})


class ValorDuplicadoError(ErrorDominio):
    status_code = 409
    codigo = "valor_duplicado"
    mensaje = "El valor ya existe y debe ser único."

    def __init__(self, campo: str, valor):
        super().__init__(
            f"Ya existe un registro con {campo} = {valor}.",
            detalles={"campo": campo, "valor": str(valor)},
        )


# ----------------------------------------------------------------------
# Reglas de negocio
# ----------------------------------------------------------------------
class ReglaNegocioError(ErrorDominio):
    status_code = 422
    codigo = "regla_negocio"
    mensaje = "La operación viola una regla de negocio."


class StockInsuficienteError(ReglaNegocioError):
    codigo = "stock_insuficiente"

    def __init__(self, sku: str, solicitado: int, disponible: int):
        super().__init__(
            f"Stock insuficiente para el SKU {sku}: "
            f"solicitado {solicitado}, disponible {disponible}.",
            detalles={"sku": sku, "solicitado": solicitado, "disponible": disponible},
        )
        self.sku = sku
        self.solicitado = solicitado
        self.disponible = disponible


class PrecioInvalidoError(ReglaNegocioError):
    codigo = "precio_invalido"
    mensaje = "El precio debe ser mayor que cero."


class CarritoVacioError(ReglaNegocioError):
    codigo = "carrito_vacio"
    mensaje = "No se puede confirmar una venta con el carrito vacío."


class ProductoConVentasError(ReglaNegocioError):
    codigo = "producto_con_ventas"
    mensaje = (
        "El producto tiene ventas asociadas y no puede eliminarse fisicamente. "
        "Use la desactivacion (borrado logico)."
    )


class VentaNoAnulableError(ReglaNegocioError):
    codigo = "venta_no_anulable"
    mensaje = "La venta no puede anularse en su estado actual."


class DevolucionInvalidaError(ReglaNegocioError):
    codigo = "devolucion_invalida"
    mensaje = "La devolución solicitada no es válida."


class ArchivoInvalidoError(ReglaNegocioError):
    codigo = "archivo_invalido"
    mensaje = "El archivo enviado no es válido."
