"""Aritmetica monetaria con Decimal.

Regla del proyecto: el precio de la variante YA INCLUYE IGV.
El comprobante desglosa hacia atras, garantizando que
base_imponible + igv == total, exactamente, sin descuadres de centimos.
"""

from decimal import ROUND_HALF_UP, Decimal

DOS_DECIMALES = Decimal("0.01")
CERO = Decimal("0.00")
UNO = Decimal("1")


def a_decimal(valor) -> Decimal:
    """Convierte cualquier numero a Decimal sin pasar por float."""
    if isinstance(valor, Decimal):
        return valor
    return Decimal(str(valor))


def redondear(valor) -> Decimal:
    """Redondea a 2 decimales con la regla comercial (medio hacia arriba)."""
    return a_decimal(valor).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)


def desglosar_igv(total_con_igv: Decimal, tasa: Decimal) -> tuple[Decimal, Decimal]:
    """Separa un importe que ya incluye IGV en (base_imponible, igv).

    Se redondea el IGV y la base se calcula por diferencia, de modo que
    la suma siempre reconstruye el total exacto que paga el cliente.
    """
    total = redondear(total_con_igv)
    tasa = a_decimal(tasa)

    if tasa <= 0:
        return total, CERO

    igv = redondear(total * tasa / (UNO + tasa))
    base = total - igv
    return base, igv


def repartir_descuento(
    descuento_total: Decimal, importes_linea: list[Decimal]
) -> list[Decimal]:
    """Reparte un descuento global entre las lineas, en forma proporcional.

    La ultima linea absorbe el residuo del redondeo para que la suma de los
    descuentos por linea coincida exactamente con el descuento global.
    """
    descuento_total = redondear(descuento_total)
    if descuento_total <= CERO or not importes_linea:
        return [CERO for _ in importes_linea]

    total_bruto = sum(importes_linea, CERO)
    if total_bruto <= CERO:
        return [CERO for _ in importes_linea]

    repartos: list[Decimal] = []
    acumulado = CERO

    for indice, importe in enumerate(importes_linea):
        es_ultima = indice == len(importes_linea) - 1
        if es_ultima:
            parte = descuento_total - acumulado
        else:
            parte = redondear(descuento_total * importe / total_bruto)
            acumulado += parte
        repartos.append(parte)

    return repartos


def formatear(valor, simbolo: str = "S/") -> str:
    """Formatea un importe para mostrarlo en pantalla."""
    return f"{simbolo} {redondear(valor):,.2f}"
