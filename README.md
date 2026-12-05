# Sistema de Catálogo y Ventas de Ropa

Sistema completo para una tienda de ropa que maneja inventario **por talla y color**.
Dos roles: **administrador** (gestiona catálogo y stock) y **vendedor** (registra ventas).

Construido con FastAPI + SQLAlchemy 2.0 + SQLite, preparado para migrar a PostgreSQL
cambiando una sola línea del `.env`.

### Novedades (octubre 2026)

- **Diseño nuevo**: tipografía Fraunces + Manrope, paleta terracota y crema. Los visitantes
  ven una tienda con portada; el personal trabaja con un menú lateral.
- **Prendas ilustradas**: si un producto no tiene foto, se dibuja su silueta (polo, camisa,
  jean, casaca, vestido, gorro, correa) en el color real de la variante
  (`app/utils/ilustraciones.py`). Al subir una foto, esa foto la reemplaza.
- **Vender en una sola pantalla** (`/carrito`): buscar por SKU, nombre o color, agregar con
  un clic, cambiar cantidades con − / +, y cobrar eligiendo cliente, método de pago,
  descuento y vuelto en el mismo formulario. Al ingresar, el vendedor cae directo aquí y el
  administrador en su panel.
- **Ficha de producto** con la disponibilidad como tabla color × talla; el personal toca
  una casilla y la agrega a la venta.
- **Panel del administrador** con lo vendido hoy, ventas de los últimos 14 días y métodos
  de pago de los últimos 30.
- **Correcciones**: los filtros en "Todas" ya no rompen el catálogo, ventas, inventario ni
  reportes; las redirecciones solo aceptan rutas internas (`//otro-sitio` incluido); la
  cookie de sesión se llama `tienda_sesion` para no chocar con otros sistemas del mismo
  localhost; y `sqlite:///./tienda.db` siempre apunta a la carpeta del proyecto, aunque el
  servidor se lance desde otra carpeta.
- Textos con tildes en toda la interfaz y en los datos de prueba.

---

## Requisitos previos

- **Python 3.11 o superior** — [python.org/downloads](https://www.python.org/downloads/)
  > En Windows, al instalar marque la casilla **"Add Python to PATH"**.
  > Compruebe la instalación con `python --version`.
- Conexión a internet la primera vez (Tailwind se carga desde CDN).

---

## Instalación y ejecución

### 1. Crear el entorno virtual

**Windows (PowerShell):**
```powershell
cd tienda-jugando
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Linux / macOS:**
```bash
cd tienda-jugando
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Instalar dependencias

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Crear el archivo de configuración

**Windows:**
```powershell
copy .env.example .env
```

**Linux / macOS:**
```bash
cp .env.example .env
```

Genere una clave secreta propia y péguela en `SECRET_KEY`:

```bash
python -c "from app.security import generar_clave_secreta; print(generar_clave_secreta())"
```

### 4. Cargar la base de datos con datos de prueba

```bash
python -m scripts.seed
```

Esto crea el esquema completo y carga: 3 usuarios, 6 categorías, 16 productos con
sus variantes, 8 clientes, ~25 ventas repartidas en los últimos 45 días y algunas
devoluciones. Para vaciar y volver a cargar:

```bash
python -m scripts.seed --reset
```

### 5. Arrancar la aplicación

```bash
python run.py
```

O directamente con uvicorn:

```bash
uvicorn app.main:app --reload
```

Abra **http://127.0.0.1:8000**

### 6. Credenciales de prueba

| Rol | Usuario | Contraseña |
|---|---|---|
| Administrador | `admin` | `Admin123!` |
| Vendedor | `vendedor1` | `Vendedor123!` |
| Vendedor | `vendedor2` | `Vendedor123!` |

### 7. Ejecutar las pruebas

```bash
pytest
```

Con informe de cobertura:

```bash
pytest --cov=app --cov-report=term-missing
```

---

## Qué hace cada rol

| | Administrador | Vendedor |
|---|:---:|:---:|
| Ver catálogo | sí | sí |
| Registrar ventas | sí | sí |
| Registrar devoluciones | sí | sí |
| Gestionar clientes | sí | sí |
| Ver todas las ventas | sí | solo las suyas |
| CRUD de categorías / productos / variantes | sí | no |
| Ingresos y ajustes de inventario | sí | no |
| Anular ventas | sí | no |
| Reportes | sí | no |

---

## Rutas principales

### Vistas (HTML)

| Ruta | Descripción |
|---|---|
| `/` | Portada con novedades |
| `/catalogo` | Catálogo con búsqueda, filtros y paginación |
| `/producto/{slug}` | Ficha con todas las variantes |
| `/login` · `/logout` | Acceso al sistema |
| `/carrito` | Venta en curso y cierre |
| `/ventas` · `/ventas/{id}/comprobante` | Histórico y comprobante imprimible |
| `/devoluciones` · `/devoluciones/nueva/{venta_id}` | Devoluciones |
| `/clientes` | Gestión de clientes |
| `/inventario` · `/inventario/variante/{id}` | Bitácora y kardex |
| `/reportes` | Ventas por fecha, más vendidos, stock crítico |
| `/admin` | Panel de administración |

### API JSON

Documentación interactiva en **`/docs`** (Swagger) y **`/redoc`**.

| Método | Ruta | Descripción |
|---|---|---|
| `POST` | `/api/auth/login` | Iniciar sesión |
| `GET` | `/api/catalogo` | Catálogo con filtros y paginación |
| `GET/POST/PATCH/DELETE` | `/api/categorias` · `/api/productos` · `/api/variantes` | CRUD |
| `GET/POST/DELETE` | `/api/carrito` · `/api/carrito/items` | Carrito |
| `POST` | `/api/ventas` | Confirmar venta (transacción atómica) |
| `POST` | `/api/ventas/{id}/anular` | Anular y reponer stock |
| `POST` | `/api/devoluciones` | Registrar devolución |
| `POST` | `/api/inventario/ingresos` · `/api/inventario/ajustes` | Movimientos de stock |
| `GET` | `/api/reportes/*` | Los tres reportes |

---

## Arquitectura

Cuatro capas, con dependencias en una sola dirección:

```
router  →  service  →  repository  →  model
```

- **`routers/`** — reciben la petición, arman el esquema y delegan. **Cero lógica de negocio.**
- **`services/`** — toda la lógica y el control transaccional (`commit` / `rollback`).
- **`repositories/`** — solo consultas. Nunca hacen `commit`.
- **`models/`** — SQLAlchemy 2.0 con las reglas duras en `CHECK` y `UNIQUE`.

```
jugando/
├── .env                      # configuración (no versionado)
├── requirements.txt
├── alembic.ini · migrations/ # migraciones
├── run.py                    # arranque en desarrollo
├── app/
│   ├── main.py               # fábrica de la app
│   ├── config.py             # Settings desde .env
│   ├── database.py           # engine, sesión, obtener_db
│   ├── security.py           # bcrypt + sesión firmada
│   ├── dependencies.py       # usuario actual, requiere_rol
│   ├── exceptions.py         # excepciones propias
│   ├── error_handlers.py     # manejo centralizado
│   ├── middleware.py         # contexto de usuario y carrito
│   ├── models/               # 12 modelos
│   ├── schemas/              # Pydantic v2
│   ├── repositories/         # acceso a datos
│   ├── services/             # lógica de negocio
│   ├── routers/api/ · web/   # JSON y HTML
│   ├── templates/            # Jinja2 + Tailwind
│   ├── static/               # css, js, uploads
│   └── utils/                # dinero, slug, SKU, imágenes
├── scripts/seed.py
└── tests/
```

---

## Modelo de datos

```
Categoria 1──N Producto 1──N Variante 1──N MovimientoInventario
                                 │
Usuario 1──N Venta 1──N DetalleVenta ──┘
   │           │
   │           └──1 Cliente (opcional)
   │
   └──N Carrito 1──N ItemCarrito ──> Variante

Venta 1──N Devolucion 1──N DetalleDevolucion ──> DetalleVenta
```

| Tabla | Rol |
|---|---|
| `usuarios` | Administradores y vendedores. Contraseña en hash bcrypt. |
| `categorias` | Agrupación del catálogo. Borrado lógico. |
| `productos` | Modelo de prenda. Borrado lógico. |
| `variantes` | **Unidad real de venta**: talla + color + SKU + stock + precio. |
| `clientes` | Con validación de DNI / RUC / CE. |
| `ventas` / `detalles_venta` | Comprobante con importes e IGV congelados. |
| `devoluciones` / `detalles_devolucion` | Nota de devolución auditable. |
| `movimientos_inventario` | Bitácora inmutable de todo cambio de stock. |
| `carritos` / `items_carrito` | Venta en curso, persistida en base de datos. |

---

## Decisiones de diseño

### El precio incluye IGV

`variantes.precio` es lo que paga el cliente en caja. El comprobante desglosa hacia atrás:

```
total_bruto     = Σ (cantidad × precio_unitario)
descuento_total = descuento global, repartido proporcionalmente entre las líneas
total           = total_bruto − descuento_total
igv             = redondear(total × tasa / (1 + tasa))     ← HALF_UP, 2 decimales
base_imponible  = total − igv
```

Se redondea el IGV y la base se obtiene **por diferencia**, de modo que
`base_imponible + igv == total` siempre, sin descuadres de céntimos.
La tasa se congela en cada venta: un cambio futuro no altera lo ya emitido.

### El stock tiene un único dueño

Ningún servicio modifica `variantes.stock` directamente. Todo pasa por
`servicio_inventario`, que en la **misma transacción** actualiza el stock y escribe
el `MovimientoInventario` con `stock_anterior` y `stock_nuevo`.
**Si no hay movimiento registrado, no hubo cambio de stock.**

### La venta es atómica

```
confirmar_venta():
  BEGIN
    1. Bloquear las variantes del carrito (SELECT ... FOR UPDATE en PostgreSQL)
    2. Validar stock y estado de cada línea      → StockInsuficienteError
    3. Calcular importes, descuento e IGV
    4. Crear cabecera + líneas con snapshot histórico
    5. Descontar stock generando un movimiento por línea
    6. Marcar el carrito como CONVERTIDO
  COMMIT   ── cualquier excepción ⇒ ROLLBACK completo, stock intacto
```

### Snapshot histórico

Cada `DetalleVenta` guarda una copia del SKU, nombre, talla y color del momento de
la venta. Si mañana se renombra la prenda o cambia su SKU, el comprobante emitido
sigue siendo fiel a lo que se vendió ese día.

### Reglas duras

| Regla | Dónde se aplica |
|---|---|
| No vender sin stock | `servicio_venta` + `CHECK stock >= 0` |
| Precio siempre > 0 | Pydantic + `CHECK precio > 0` |
| SKU único | `UNIQUE` en la tabla + validación en el servicio |
| Talla + color únicos por producto | `UNIQUE(producto_id, talla, color)` |
| Producto con ventas no se borra | `servicio_producto.eliminar` → borrado lógico |
| Cliente con ventas no se borra | `servicio_cliente.eliminar` → borrado lógico |
| No devolver más de lo vendido | `CHECK cantidad_devuelta <= cantidad` + servicio |
| Nunca sin administrador activo | `servicio_auth` |

### Manejo de errores

Todas las excepciones del dominio heredan de `ErrorDominio`. Un único manejador
central las traduce: las rutas `/api` responden JSON con `{codigo, mensaje, detalles}`;
las vistas web muestran una página de error o vuelven atrás con un aviso.
**Ningún endpoint captura excepciones.**

---

## Migrar a PostgreSQL

1. Instalar el driver:
   ```bash
   pip install "psycopg[binary]==3.2.3"
   ```
2. Cambiar una línea del `.env`:
   ```ini
   DATABASE_URL=postgresql+psycopg://usuario:clave@localhost:5432/tienda
   ```
3. Aplicar el esquema:
   ```bash
   alembic revision --autogenerate -m "esquema inicial"
   alembic upgrade head
   ```

No hay que tocar ninguna línea de código. En PostgreSQL el bloqueo de filas
durante la venta pasa a ser un `SELECT ... FOR UPDATE` real.

---

## Variables de entorno

| Variable | Por defecto | Qué controla |
|---|---|---|
| `SECRET_KEY` | — | Firma de la cookie de sesión. **Cambiar siempre.** |
| `SESSION_MAX_AGE` | `28800` | Duración de la sesión en segundos |
| `DATABASE_URL` | `sqlite:///./tienda.db` | Conexión a la base |
| `TASA_IGV` | `0.18` | Tasa de IGV como fracción |
| `SIMBOLO_MONEDA` | `S/` | Símbolo mostrado en la interfaz |
| `SERIE_VENTA` | `V001` | Prefijo del correlativo de venta |
| `SERIE_DEVOLUCION` | `D001` | Prefijo del correlativo de devolución |
| `ITEMS_POR_PAGINA` | `12` | Tamaño de página del catálogo |
| `STOCK_CRITICO_DEFAULT` | `5` | Umbral por defecto de reposición |
| `MAX_UPLOAD_SIZE_MB` | `5` | Tamaño máximo de imagen |
| `EXTENSIONES_PERMITIDAS` | `.jpg,.jpeg,.png,.webp` | Formatos de imagen aceptados |

En producción la app **se niega a arrancar** si `SECRET_KEY` conserva el valor de ejemplo.

---

## Problemas frecuentes

| Síntoma | Solución |
|---|---|
| `Python was not found` (Windows) | Instale Python 3.11+ y marque "Add Python to PATH". |
| `ModuleNotFoundError: No module named 'app'` | Ejecute los comandos desde la raíz del proyecto, con el entorno virtual activo. |
| `ValidationError` al arrancar | Falta el `.env`. Cópielo desde `.env.example`. |
| La base ya tiene datos | `python -m scripts.seed --reset` |
| La interfaz se ve sin estilos | Tailwind se carga por CDN: revise la conexión a internet. |
| `no such table` | Ejecute `python -m scripts.seed` para crear el esquema. |
