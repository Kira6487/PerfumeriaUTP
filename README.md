# PerfumeriaUTP

Aplicacion web en Flask conectada a PostgreSQL para catalogo de perfumes, reservas, aprobacion administrativa, entregas, pedidos e ingresos de inventario.

## Estructura MVC

```text
PerfumeriaUTP/
|-- run.py
|-- app/
|   |-- controllers/      # Rutas Flask y coordinacion de peticiones
|   |-- models/           # Un archivo por entidad de dominio
|   |-- repositories/     # Consultas SQL y persistencia PostgreSQL
|   |-- services/         # Reglas de negocio y logistica
|   |-- libraries/        # DB, seguridad, formatos e imagenes
|   `-- views/
|       |-- templates/    # HTML separado por pantalla y parcial
|       `-- static/
|           |-- css/      # CSS separado por modulo visual
|           |-- js/       # JS separado por modulo
|           `-- images/   # Imagenes del catalogo
|-- db/                   # Ajustes SQL controlados
|-- requirements.txt
`-- .venv/                # Solo dependencias instaladas, no codigo del proyecto
```

El entorno virtual `.venv` no debe contener el codigo de la aplicacion. Su funcion es aislar las librerias Python instaladas para este proyecto.

## Requisitos

- PostgreSQL local con la base `PerfumeriaUTP`
- Usuario `postgres`
- Contrasena `admin`
- Python 3.12 o el runtime incluido en Codex

## Instalacion

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

La conexion se configura en `.env`:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=PerfumeriaUTP
DB_USER=postgres
DB_PASSWORD=admin
PRODUCT_IMAGE_DIR=app/views/static/images
PRODUCT_IMAGE_STATIC_PREFIX=images
```

## Ejecutar

El ajuste `db/001_fix_delivery_trigger_order.sql` ya fue aplicado en la base local. Mantiene la logica existente y solo renombra el trigger de cierre para que se ejecute despues del descuento de stock.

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

## Flujo logistico implementado

- El cliente crea una reserva en estado `Open`; esto valida disponibilidad, pero no compromete stock todavia.
- El administrador aprueba la reserva; la reserva pasa a `Approved` y PostgreSQL mueve cantidades a `comprometido`.
- El administrador registra la entrega; se registra salida, baja `comprometido`, descuenta `stock` fisico y cierra la reserva si quedo entregada.
- El administrador registra ingresos directos de inventario con costo unitario.
- El administrador registra pedidos pendientes, que aumentan `pedido` y por tanto `disponible`.
- El administrador recibe pedidos pendientes, lo que genera entrada fisica y descuenta `pedido`.
- El panel administrativo muestra stock, reservas abiertas, reservas aprobadas, ingresos, pedidos, alertas operativas e historial.

No se incluyo analitica ni machine learning en esta etapa.
