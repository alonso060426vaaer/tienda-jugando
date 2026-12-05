"""Normalizacion de texto: slugs y codigos derivados de nombres."""

import re
import unicodedata


def quitar_tildes(texto: str) -> str:
    """Elimina tildes y dieresis conservando las letras base."""
    normalizado = unicodedata.normalize("NFKD", texto)
    return "".join(caracter for caracter in normalizado if not unicodedata.combining(caracter))


def generar_slug(texto: str, maximo: int = 120) -> str:
    """Convierte un texto libre en un slug apto para URL.

    Ejemplo: "Polo Basico Algodon Pima" -> "polo-basico-algodon-pima"
    """
    limpio = quitar_tildes(texto).lower()
    limpio = re.sub(r"[^a-z0-9]+", "-", limpio)
    limpio = re.sub(r"-{2,}", "-", limpio).strip("-")
    return limpio[:maximo] or "sin-nombre"


def abreviar(texto: str, longitud: int = 3) -> str:
    """Devuelve las primeras letras utiles de un texto, en mayusculas.

    Se usa para armar los prefijos de los SKU: "Casaca" -> "CAS".
    """
    limpio = re.sub(r"[^A-Za-z0-9]", "", quitar_tildes(texto)).upper()
    return (limpio[:longitud] or "XXX").ljust(longitud, "X")
