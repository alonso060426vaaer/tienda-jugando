"""Generacion de codigos SKU y correlativos de documentos."""

from app.utils.texto import abreviar

SEPARADOR = "-"


def generar_sku(nombre_producto: str, talla: str, color: str, secuencia: int) -> str:
    """Arma un SKU legible a partir del producto, la talla y el color.

    Ejemplo: ("Polo Basico", "M", "Negro", 7) -> "POL-M-NEG-0007"
    La unicidad final la garantiza la restriccion UNIQUE de la tabla; el
    servicio reintenta con la siguiente secuencia si hay colision.
    """
    prefijo = abreviar(nombre_producto, 3)
    codigo_talla = abreviar(str(talla).replace("T_", ""), 3).rstrip("X") or "UNI"
    codigo_color = abreviar(color, 3)
    return SEPARADOR.join([prefijo, codigo_talla, codigo_color, f"{secuencia:04d}"])


def generar_correlativo(serie: str, numero: int, ancho: int = 6) -> str:
    """Arma el codigo de un documento: ("V001", 12) -> "V001-000012"."""
    return f"{serie}{SEPARADOR}{numero:0{ancho}d}"
