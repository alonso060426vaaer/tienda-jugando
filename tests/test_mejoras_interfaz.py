"""Pruebas de los ajustes de interfaz y seguridad de las vistas."""

import asyncio
from types import SimpleNamespace

import pytest

from app.config import DIRECTORIO_RAIZ, Configuracion
from app.middleware import FiltrosVaciosMiddleware
from app.security import destino_seguro
from app.utils.ilustraciones import color_hex, ilustracion_producto, silueta_de


# ----------------------------------------------------------------------
# Redirecciones: solo rutas internas
# ----------------------------------------------------------------------
@pytest.mark.parametrize(
    "destino, esperado",
    [
        ("/carrito", "/carrito"),
        ("/producto/polo?x=1", "/producto/polo?x=1"),
        ("//evil.com", "/"),
        ("/\\evil.com", "/"),
        ("https://evil.com", "/"),
        ("", "/"),
        (None, "/"),
    ],
)
def test_destino_seguro(destino, esperado):
    assert destino_seguro(destino) == esperado


def test_destino_seguro_respeta_el_valor_por_defecto():
    assert destino_seguro("//evil.com", "/carrito") == "/carrito"


# ----------------------------------------------------------------------
# Filtros vacios: "Todas" no debe romper la conversion de tipos
# ----------------------------------------------------------------------
def _query_que_llega(query_string: bytes, metodo: str = "GET") -> bytes:
    recibido = {}

    async def app(scope, receive, send):
        recibido["query"] = scope["query_string"]

    scope = {"type": "http", "method": metodo, "query_string": query_string}
    asyncio.run(FiltrosVaciosMiddleware(app)(scope, None, None))
    return recibido["query"]


def test_filtros_vacios_se_descartan():
    assert _query_que_llega(b"q=&categoria_id=&talla=M&orden=relevancia") == b"talla=M&orden=relevancia"


def test_filtros_con_tildes_se_conservan():
    assert _query_que_llega(b"q=algod%C3%B3n&color=") == b"q=algod%C3%B3n"


def test_post_no_se_toca():
    assert _query_que_llega(b"a=", metodo="POST") == b"a="


# ----------------------------------------------------------------------
# La base SQLite relativa se ancla a la carpeta del proyecto
# ----------------------------------------------------------------------
def test_sqlite_relativa_apunta_al_proyecto():
    config = Configuracion(database_url="sqlite:///./tienda.db")
    assert config.database_url == "sqlite:///" + (DIRECTORIO_RAIZ / "tienda.db").resolve().as_posix()


@pytest.mark.parametrize("url", ["sqlite://", "sqlite:///:memory:", "postgresql+psycopg://u:c@h/db"])
def test_otras_urls_no_cambian(url):
    assert Configuracion(database_url=url).database_url == url


# ----------------------------------------------------------------------
# Ilustraciones de producto
# ----------------------------------------------------------------------
def _producto(nombre, categoria, colores=("Negro",), imagen=None):
    variantes = [SimpleNamespace(color=c, activo=True, stock=3) for c in colores]
    return SimpleNamespace(
        id=1,
        nombre=nombre,
        imagen=imagen,
        categoria=SimpleNamespace(nombre=categoria),
        colores_disponibles=list(colores),
        variantes_activas=variantes,
    )


@pytest.mark.parametrize(
    "nombre, categoria, esperada",
    [
        ("Jean Mom Fit Tiro Alto", "Pantalones", "pantalon"),
        ("Pantalón Chino Casual", "Pantalones", "pantalon"),
        ("Gorro de Lana Tejido", "Accesorios", "gorro"),
        ("Blusa Satinada Manga Corta", "Camisas", "camisa"),
        ("Chompa Lana Alpaca", "Casacas", "casaca"),
        ("Vestido Midi Floreado", "Vestidos", "vestido"),
        ("Prenda sin pistas", "Otros", "polo"),
    ],
)
def test_silueta_segun_nombre(nombre, categoria, esperada):
    assert silueta_de(_producto(nombre, categoria)) == esperada


def test_color_conocido_y_desconocido():
    assert color_hex("Azul Marino") == "#23345c"
    assert color_hex("VERDE MILITAR") == "#5a6440"
    assert color_hex("Fucsia neón").startswith("hsl(")


def test_ilustracion_usa_la_foto_si_existe():
    html = ilustracion_producto(_producto("Polo", "Polos", imagen="uploads/productos/a.webp"), "w-full")
    assert html.startswith("<img") and "/static/uploads/productos/a.webp" in html


def test_ilustracion_svg_escapa_el_nombre():
    html = ilustracion_producto(_producto('Polo "<b>"', "Polos"))
    assert html.startswith("<svg") and "<b>" not in html
