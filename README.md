# PerfumeríaUTP

Aplicación web en Flask conectada a PostgreSQL para catálogo de perfumes, reservas, aprobación administrativa, entregas e ingresos de inventario.

## Requisitos

- PostgreSQL local con la base `PerfumeriaUTP`
- Usuario `postgres`
- Contraseña `admin`
- Python 3.12 o el runtime incluido en Codex

## Instalación

El entorno virtual ya fue creado en `.venv` con estas dependencias:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

La conexión se configura en `.env`:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=PerfumeriaUTP
DB_USER=postgres
DB_PASSWORD=admin
```

## Ejecutar

El ajuste `db/001_fix_delivery_trigger_order.sql` ya fue aplicado en la base local. Mantiene la lógica existente y solo renombra el trigger de cierre para que se ejecute después del descuento de stock.

```powershell
.\.venv\Scripts\python.exe run.py
```

Luego abre:

```text
http://127.0.0.1:5000
```

## Usuarios de prueba

- Admin: `admin` / `admin123`
- Cliente: `luisp` / `cliente123`

## Funciones incluidas

- Inicio de sesión con redirección por rol.
- Registro de usuarios cliente.
- Catálogo con búsqueda, filtros y tarjetas visuales.
- Reserva de productos disponibles en estado `Open`.
- Panel admin con stock desde `vw_catalogo_productos` y `vw_alerta_stock`.
- Aprobación de reservas, pasando artículos a comprometido mediante triggers PostgreSQL.
- Registro de entregas con salida de mercadería y cierre de reservas aprobadas.
- Registro de ingresos de inventario usando los triggers de costo promedio y stock físico.
- Vistas de analítica básica con productos visitados, reservados y alertas de stock.
