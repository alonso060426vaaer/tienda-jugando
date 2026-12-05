"""Calculo de metadatos de paginacion, compartido por servicios y vistas."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MetadatosPagina:
    """Todo lo que la plantilla necesita para pintar el paginador."""

    pagina: int
    tamano: int
    total: int

    @property
    def total_paginas(self) -> int:
        if self.total == 0:
            return 1
        return -(-self.total // self.tamano)  # division entera hacia arriba

    @property
    def hay_anterior(self) -> bool:
        return self.pagina > 1

    @property
    def hay_siguiente(self) -> bool:
        return self.pagina < self.total_paginas

    @property
    def offset(self) -> int:
        return (self.pagina - 1) * self.tamano

    def rango_visible(self, ventana: int = 2) -> list[int]:
        """Numeros de pagina a mostrar alrededor de la pagina actual."""
        inicio = max(1, self.pagina - ventana)
        fin = min(self.total_paginas, self.pagina + ventana)
        return list(range(inicio, fin + 1))


def calcular_offset(pagina: int, tamano: int) -> int:
    """Traduce (pagina, tamano) al OFFSET de la consulta SQL."""
    return max(0, (max(1, pagina) - 1) * tamano)
