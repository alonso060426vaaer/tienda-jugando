"""Carga de datos de prueba realistas.

Uso:
    python -m scripts.seed          # crea el esquema y carga los datos
    python -m scripts.seed --reset  # borra todo y vuelve a cargar

Genera: usuarios, categorias, productos con variantes, clientes,
ventas con su descuento de stock y una devolucion de ejemplo.
"""

import random
import sys
from datetime import datetime, timedelta
from decimal import Decimal

from app.config import config
from app.database import SesionLocal, crear_tablas, eliminar_tablas
from app.models.cliente import Cliente
from app.models.enums import (
    EstadoCarrito,
    Genero,
    MetodoPago,
    RolUsuario,
    Talla,
    TipoDocumento,
    TipoMovimiento,
)
from app.models.carrito import Carrito, ItemCarrito
from app.models.categoria import Categoria
from app.models.producto import Producto
from app.models.usuario import Usuario
from app.models.variante import Variante
from app.schemas.devolucion import DevolucionCrear, ItemDevolucion
from app.schemas.venta import VentaConfirmar
from app.security import hashear_password
from app.services.servicio_devolucion import ServicioDevolucion
from app.services.servicio_inventario import ServicioInventario
from app.services.servicio_venta import ServicioVenta
from app.utils.sku import generar_sku
from app.utils.texto import generar_slug

# Semilla fija para que el seed sea reproducible entre ejecuciones.
random.seed(2024)

COLORES = ["Negro", "Blanco", "Azul Marino", "Gris Melange", "Beige", "Verde Militar", "Rojo"]

CATEGORIAS = [
    ("Polos", "Polos de algodón en manga corta y larga"),
    ("Camisas", "Camisas casuales y de vestir"),
    ("Pantalones", "Jeans, chinos y pantalones de vestir"),
    ("Casacas", "Casacas, chompas y abrigos"),
    ("Vestidos", "Vestidos casuales y de fiesta"),
    ("Accesorios", "Gorros, correas, medias y bufandas"),
]

# (categoria, nombre, marca, genero, precio_base, tallas)
PRODUCTOS = [
    ("Polos", "Polo Básico Algodón Pima", "Andes Wear", Genero.UNISEX, "49.90",
     [Talla.S, Talla.M, Talla.L, Talla.XL]),
    ("Polos", "Polo Oversize Estampado", "Urbano", Genero.HOMBRE, "69.90",
     [Talla.M, Talla.L, Talla.XL]),
    ("Polos", "Polo Cuello V Mujer", "Andes Wear", Genero.MUJER, "54.90",
     [Talla.XS, Talla.S, Talla.M, Talla.L]),
    ("Camisas", "Camisa Lino Manga Larga", "Costa Norte", Genero.HOMBRE, "129.90",
     [Talla.S, Talla.M, Talla.L, Talla.XL]),
    ("Camisas", "Blusa Satinada Manga Corta", "Bellezza", Genero.MUJER, "119.90",
     [Talla.XS, Talla.S, Talla.M, Talla.L]),
    ("Pantalones", "Jean Slim Fit Elastizado", "Denim Co", Genero.HOMBRE, "159.90",
     [Talla.T_30, Talla.T_32, Talla.T_34, Talla.T_36]),
    ("Pantalones", "Jean Mom Fit Tiro Alto", "Denim Co", Genero.MUJER, "169.90",
     [Talla.T_26, Talla.T_28, Talla.T_30, Talla.T_32]),
    ("Pantalones", "Pantalón Chino Casual", "Costa Norte", Genero.HOMBRE, "139.90",
     [Talla.T_30, Talla.T_32, Talla.T_34]),
    ("Casacas", "Casaca Denim Clasica", "Denim Co", Genero.UNISEX, "219.90",
     [Talla.S, Talla.M, Talla.L, Talla.XL]),
    ("Casacas", "Chompa Lana Alpaca", "Andes Wear", Genero.UNISEX, "249.90",
     [Talla.S, Talla.M, Talla.L]),
    ("Casacas", "Cortavientos Impermeable", "Urbano", Genero.UNISEX, "189.90",
     [Talla.M, Talla.L, Talla.XL, Talla.XXL]),
    ("Vestidos", "Vestido Midi Floreado", "Bellezza", Genero.MUJER, "179.90",
     [Talla.XS, Talla.S, Talla.M, Talla.L]),
    ("Vestidos", "Vestido Casual Tejido", "Bellezza", Genero.MUJER, "149.90",
     [Talla.S, Talla.M, Talla.L]),
    ("Accesorios", "Gorro de Lana Tejido", "Andes Wear", Genero.UNISEX, "39.90",
     [Talla.UNICA]),
    ("Accesorios", "Correa de Cuero Genuino", "Costa Norte", Genero.HOMBRE, "79.90",
     [Talla.UNICA]),
    ("Polos", "Polo Niño Manga Corta", "Urbano", Genero.NINO, "34.90",
     [Talla.XS, Talla.S, Talla.M]),
]

CLIENTES = [
    (TipoDocumento.DNI, "45781236", "María Fernanda Quispe Rojas", "mquispe@correo.pe", "987654321"),
    (TipoDocumento.DNI, "70123489", "Carlos Alberto Mendoza Vega", "cmendoza@correo.pe", "912345678"),
    (TipoDocumento.DNI, "08912345", "Rosa Elvira Chávez Díaz", None, "998877665"),
    (TipoDocumento.RUC, "20512345678", "Textiles del Sur SAC", "compras@textilessur.pe", "014567890"),
    (TipoDocumento.DNI, "76543210", "José Luis Ramírez Soto", "jramirez@correo.pe", "965432109"),
    (TipoDocumento.CE, "001234567", "Ana Sofía Betancourt", "abetancourt@correo.pe", "944556677"),
    (TipoDocumento.DNI, "41236589", "Lucía Paredes Huamán", None, "933221100"),
    (TipoDocumento.SIN_DOCUMENTO, None, "Cliente de mostrador", None, None),
]

USUARIOS = [
    (config.admin_username, config.admin_email, "Administrador del Sistema",
     config.admin_password, RolUsuario.ADMIN),
    ("vendedor1", "ana.torres@tienda.pe", "Ana Torres Palomino", "Vendedor123!", RolUsuario.VENDEDOR),
    ("vendedor2", "luis.garcia@tienda.pe", "Luis García Mejía", "Vendedor123!", RolUsuario.VENDEDOR),
]


def crear_usuarios(db) -> list[Usuario]:
    """Crea el administrador y dos vendedores."""
    usuarios = []
    for username, email, nombre, password, rol in USUARIOS:
        usuario = Usuario(
            username=username,
            email=email,
            nombre_completo=nombre,
            password_hash=hashear_password(password),
            rol=rol,
            activo=True,
        )
        db.add(usuario)
        usuarios.append(usuario)

    db.flush()
    print(f"  {len(usuarios)} usuarios")
    return usuarios


def crear_categorias(db) -> dict[str, Categoria]:
    categorias = {}
    for nombre, descripcion in CATEGORIAS:
        categoria = Categoria(
            nombre=nombre,
            slug=generar_slug(nombre),
            descripcion=descripcion,
            activo=True,
        )
        db.add(categoria)
        categorias[nombre] = categoria

    db.flush()
    print(f"  {len(categorias)} categorias")
    return categorias


def crear_clientes(db) -> list[Cliente]:
    clientes = []
    for tipo, documento, nombre, email, telefono in CLIENTES:
        cliente = Cliente(
            tipo_documento=tipo,
            numero_documento=documento,
            nombre_completo=nombre,
            email=email,
            telefono=telefono,
            direccion="Av. Principal 123, Lima" if documento else None,
            activo=True,
        )
        db.add(cliente)
        clientes.append(cliente)

    db.flush()
    print(f"  {len(clientes)} clientes")
    return clientes


def crear_productos(db, categorias, admin) -> list[Variante]:
    """Crea productos con sus variantes y carga el stock inicial.

    El stock entra siempre por el servicio de inventario, nunca a mano:
    asi el kardex queda coherente desde el primer dia.
    """
    servicio_inventario = ServicioInventario(db)
    todas_las_variantes: list[Variante] = []
    total_productos = 0

    for nombre_categoria, nombre, marca, genero, precio_base, tallas in PRODUCTOS:
        producto = Producto(
            categoria_id=categorias[nombre_categoria].id,
            nombre=nombre,
            slug=generar_slug(nombre),
            descripcion=(
                f"{nombre} de {marca}. Confeccionado con materiales de primera calidad, "
                "pensado para el uso diario. Disponible en varias tallas y colores."
            ),
            marca=marca,
            genero=genero,
            imagen=None,
            activo=True,
        )
        db.add(producto)
        db.flush()
        total_productos += 1

        # Entre dos y tres colores por producto, elegidos sin repetir.
        colores = random.sample(COLORES, k=random.randint(2, 3))
        secuencia = producto.id * 100 + 1

        for color in colores:
            for talla in tallas:
                # Pequena variacion de precio por color, como en la vida real.
                ajuste = Decimal(random.choice(["0.00", "0.00", "5.00", "10.00"]))
                precio = Decimal(precio_base) + ajuste

                variante = Variante(
                    producto_id=producto.id,
                    talla=talla,
                    color=color,
                    sku=generar_sku(nombre, talla.value, color, secuencia),
                    stock=0,
                    precio=precio,
                    stock_minimo=random.choice([3, 5, 5, 8]),
                    activo=True,
                )
                db.add(variante)
                db.flush()
                secuencia += 1

                # Algunas variantes nacen ya en nivel critico, para poblar el reporte.
                stock_inicial = random.choices(
                    population=[0, 2, 4, 12, 20, 35],
                    weights=[5, 10, 15, 30, 25, 15],
                    k=1,
                )[0]

                if stock_inicial > 0:
                    servicio_inventario.registrar_entrada(
                        variante=variante,
                        cantidad=stock_inicial,
                        tipo=TipoMovimiento.INICIAL,
                        usuario_id=admin.id,
                        motivo="Carga de inventario inicial",
                    )

                todas_las_variantes.append(variante)

    db.flush()
    print(f"  {total_productos} productos con {len(todas_las_variantes)} variantes")
    return todas_las_variantes


def crear_ventas(db, vendedores, clientes, variantes, cantidad_ventas: int = 25) -> list:
    """Genera ventas pasando por el flujo real: carrito y confirmacion.

    No se insertan ventas a mano: se usa servicio_venta, de modo que el
    stock, los movimientos y los importes queden exactamente como los
    produciria la aplicacion en uso.
    """
    servicio_venta = ServicioVenta(db)
    ventas = []

    # Solo tiene sentido vender lo que tiene stock.
    disponibles = [v for v in variantes if v.stock > 0]
    if not disponibles:
        print("  0 ventas (no hay stock disponible)")
        return ventas

    for indice in range(cantidad_ventas):
        vendedor = random.choice(vendedores)

        # Se abre un carrito para el vendedor y se llena con 1 a 4 lineas.
        carrito = Carrito(usuario_id=vendedor.id, estado=EstadoCarrito.ABIERTO)
        db.add(carrito)
        db.flush()

        seleccionadas = random.sample(disponibles, k=min(len(disponibles), random.randint(1, 4)))
        lineas_agregadas = 0

        for variante in seleccionadas:
            if variante.stock <= 0:
                continue
            cantidad = min(variante.stock, random.randint(1, 2))
            db.add(
                ItemCarrito(
                    carrito_id=carrito.id,
                    variante_id=variante.id,
                    cantidad=cantidad,
                    precio_unitario=variante.precio,
                )
            )
            lineas_agregadas += 1

        if lineas_agregadas == 0:
            db.delete(carrito)
            db.flush()
            continue

        db.flush()
        db.refresh(carrito)

        # Un descuento ocasional, para que el comprobante lo ejercite.
        descuento = Decimal("0.00")
        if random.random() < 0.25:
            descuento = Decimal(random.choice(["5.00", "10.00", "20.00"]))
            descuento = min(descuento, carrito.total_bruto)

        datos = VentaConfirmar(
            cliente_id=random.choice(clientes).id if random.random() < 0.8 else None,
            metodo_pago=random.choice(list(MetodoPago)),
            descuento_total=descuento,
            observaciones=None,
        )

        try:
            venta = servicio_venta.confirmar_venta(vendedor, datos)
        except Exception as error:  # pragma: no cover - solo datos de prueba
            print(f"    venta {indice + 1} omitida: {error}")
            db.rollback()
            continue

        # Se reparten las ventas en los ultimos 45 dias para que los
        # reportes por fecha tengan algo que mostrar.
        venta.fecha = datetime.now() - timedelta(
            days=random.randint(0, 45),
            hours=random.randint(9, 20),
            minutes=random.randint(0, 59),
        )
        db.commit()

        ventas.append(venta)
        disponibles = [v for v in variantes if v.stock > 0]

    print(f"  {len(ventas)} ventas")
    return ventas


def crear_devoluciones(db, ventas, vendedores, cantidad: int = 3) -> int:
    """Registra algunas devoluciones parciales de ventas existentes."""
    servicio = ServicioDevolucion(db)
    registradas = 0

    motivos = [
        "La talla no le quedo al cliente",
        "Prenda con costura defectuosa",
        "El cliente cambio de opinion",
    ]

    for venta in random.sample(ventas, k=min(cantidad, len(ventas))):
        devolvibles = [d for d in venta.detalles if d.cantidad_devolvible > 0]
        if not devolvibles:
            continue

        detalle = random.choice(devolvibles)
        datos = DevolucionCrear(
            venta_id=venta.id,
            motivo=random.choice(motivos),
            items=[ItemDevolucion(detalle_venta_id=detalle.id, cantidad=1)],
        )

        try:
            servicio.registrar(random.choice(vendedores), datos)
            registradas += 1
        except Exception as error:  # pragma: no cover - solo datos de prueba
            print(f"    devolucion omitida: {error}")
            db.rollback()

    print(f"  {registradas} devoluciones")
    return registradas


def ejecutar(reset: bool = False) -> None:
    """Punto de entrada del seed."""
    if reset:
        print("Borrando el esquema existente...")
        eliminar_tablas()

    print("Creando el esquema...")
    crear_tablas()

    db = SesionLocal()
    try:
        if db.query(Usuario).count() > 0:
            print(
                "\nLa base ya contiene datos. Use --reset para vaciarla y volver a cargarla."
            )
            return

        print("\nCargando datos de prueba:")
        usuarios = crear_usuarios(db)
        categorias = crear_categorias(db)
        clientes = crear_clientes(db)

        admin = usuarios[0]
        vendedores = [u for u in usuarios if u.rol == RolUsuario.VENDEDOR]

        variantes = crear_productos(db, categorias, admin)
        db.commit()

        ventas = crear_ventas(db, vendedores, clientes, variantes)
        crear_devoluciones(db, ventas, vendedores)

        db.commit()

        print("\nListo. Credenciales de acceso:")
        for username, _, nombre, password, rol in USUARIOS:
            print(f"  {rol.value:9} {username:11} / {password:14} ({nombre})")
        print(f"\nBase de datos: {config.database_url}")
        print("Arranque la aplicacion con:  python run.py")

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    ejecutar(reset="--reset" in sys.argv)
