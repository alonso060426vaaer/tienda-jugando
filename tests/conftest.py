"""Fixtures compartidas por las pruebas.

Cada prueba corre sobre una base SQLite en memoria, recreada desde cero.
Ninguna prueba toca la base de desarrollo.
"""

from decimal import Decimal

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.models import Base
from app.models.carrito import Carrito, ItemCarrito
from app.models.categoria import Categoria
from app.models.cliente import Cliente
from app.models.enums import EstadoCarrito, Genero, RolUsuario, Talla, TipoDocumento
from app.models.producto import Producto
from app.models.usuario import Usuario
from app.models.variante import Variante
from app.security import hashear_password


@pytest.fixture
def engine():
    """Motor SQLite en memoria, compartido por toda la prueba."""
    motor = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    # Sin esto SQLite ignora las claves foraneas y los CHECK de integridad.
    @event.listens_for(motor, "connect")
    def _activar_claves_foraneas(conexion, _registro):
        cursor = conexion.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(motor)
    yield motor
    Base.metadata.drop_all(motor)
    motor.dispose()


@pytest.fixture
def db(engine):
    """Sesion de base de datos para la prueba."""
    Sesion = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    sesion = Sesion()
    try:
        yield sesion
    finally:
        sesion.close()


# ----------------------------------------------------------------------
# Usuarios
# ----------------------------------------------------------------------
@pytest.fixture
def admin(db) -> Usuario:
    usuario = Usuario(
        username="admin",
        email="admin@tienda.pe",
        nombre_completo="Administrador de Prueba",
        password_hash=hashear_password("Admin123!"),
        rol=RolUsuario.ADMIN,
        activo=True,
    )
    db.add(usuario)
    db.commit()
    return usuario


@pytest.fixture
def vendedor(db) -> Usuario:
    usuario = Usuario(
        username="vendedor",
        email="vendedor@tienda.pe",
        nombre_completo="Vendedor de Prueba",
        password_hash=hashear_password("Vendedor123!"),
        rol=RolUsuario.VENDEDOR,
        activo=True,
    )
    db.add(usuario)
    db.commit()
    return usuario


@pytest.fixture
def cliente(db) -> Cliente:
    registro = Cliente(
        tipo_documento=TipoDocumento.DNI,
        numero_documento="45781236",
        nombre_completo="Maria Quispe Rojas",
        activo=True,
    )
    db.add(registro)
    db.commit()
    return registro


# ----------------------------------------------------------------------
# Catalogo
# ----------------------------------------------------------------------
@pytest.fixture
def categoria(db) -> Categoria:
    registro = Categoria(nombre="Polos", slug="polos", activo=True)
    db.add(registro)
    db.commit()
    return registro


@pytest.fixture
def producto(db, categoria) -> Producto:
    registro = Producto(
        categoria_id=categoria.id,
        nombre="Polo Basico",
        slug="polo-basico",
        marca="Andes Wear",
        genero=Genero.UNISEX,
        activo=True,
    )
    db.add(registro)
    db.commit()
    return registro


@pytest.fixture
def crear_variante(db, producto):
    """Fabrica de variantes con stock, para armar escenarios a medida."""

    def _crear(
        *,
        sku: str = "POL-M-NEG-0001",
        talla: Talla = Talla.M,
        color: str = "Negro",
        precio: str = "50.00",
        stock: int = 10,
        stock_minimo: int = 5,
        activo: bool = True,
    ) -> Variante:
        variante = Variante(
            producto_id=producto.id,
            talla=talla,
            color=color,
            sku=sku,
            stock=stock,
            precio=Decimal(precio),
            stock_minimo=stock_minimo,
            activo=activo,
        )
        db.add(variante)
        db.commit()
        return variante

    return _crear


@pytest.fixture
def variante(crear_variante) -> Variante:
    """Variante estandar: 10 unidades a 50.00 (IGV incluido)."""
    return crear_variante()


# ----------------------------------------------------------------------
# Carrito
# ----------------------------------------------------------------------
@pytest.fixture
def carrito_con(db, vendedor):
    """Devuelve una funcion que arma un carrito abierto con las lineas dadas."""

    def _armar(lineas: list[tuple[Variante, int]]) -> Carrito:
        carrito = Carrito(usuario_id=vendedor.id, estado=EstadoCarrito.ABIERTO)
        db.add(carrito)
        db.flush()

        for variante_linea, cantidad in lineas:
            db.add(
                ItemCarrito(
                    carrito_id=carrito.id,
                    variante_id=variante_linea.id,
                    cantidad=cantidad,
                    precio_unitario=variante_linea.precio,
                )
            )

        db.commit()
        db.refresh(carrito)
        return carrito

    return _armar
