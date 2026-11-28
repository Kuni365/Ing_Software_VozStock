# Ing_Software_VozStock

VozStock es un sistema de control de inventario para almacenes de obra. Incluye el catálogo maestro de productos, proveedores, frentes de obra y conversiones de unidades, además de movimientos manuales, reportes y valorización del Release 01.

## Requisitos

- Docker con Compose.
- Python 3.12 o posterior.
- Node.js 20.19 o posterior en la rama 20, o Node.js 22.12 o posterior.

## Iniciar el entorno

Desde la raíz del repositorio, copia la configuración de ejemplo.

```powershell
Copy-Item .env.example .env
```

En Linux o macOS, usa `cp .env.example .env`. Completa `POSTGRES_PASSWORD`, `ADMIN_CONTRASENA` y una `JWT_SECRET_KEY` aleatoria de al menos 32 caracteres en tu `.env` local. Ajusta `ADMIN_NOMBRE` y `ADMIN_CORREO` para identificar al administrador inicial. `MATERIAL_SIMILITUD_UMBRAL` vale `0.4` por defecto y acepta valores entre 0 y 1.

Levanta PostgreSQL y espera a que acepte conexiones.

```powershell
docker compose up -d --wait
```

Prepara el backend desde la raíz del repositorio.

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
flask --app app db upgrade
flask --app app seed
flask --app app run --debug
```

En Linux o macOS, crea y activa el entorno con `python3.12 -m venv .venv` y `source .venv/bin/activate`. La API escucha en el puerto `5000`.

En otra terminal, abre la raíz del repositorio e inicia Vite.

```powershell
cd frontend
npm install
npm run dev
```

Abre VozStock y entra con el correo y la contraseña de administrador de tu `.env`. [Abrir VozStock](http://localhost:5173/)

## Probar el catálogo

1. En **Frentes de obra**, registra un frente, edítalo y desactívalo. Marca **Solo activos** y verifica el filtro.
2. En **Proveedores**, busca `ferreteria`. Prueba un RUC con dígito verificador incorrecto y el RUC de un proveedor sembrado para ver los mensajes correspondientes.
3. En **Productos**, registra un producto en el almacén principal. Prueba otro SKU con un nombre igual a `Cemento Sol 42.5 kg` y revisa la advertencia antes de confirmar. Busca por SKU o por categoría. El almacén se elige al registrar el producto.
4. En **Conversiones**, elige `Cable THW 14 AWG` y escribe 2 rollos en la vista previa. El resultado debe ser 200 metros.

`flask --app app db current` debe mostrar la revisión `0004 (head)`. Si actualizas una base anterior a `0003` que ya contiene movimientos, esa revisión requiere recuperar primero las cantidades base y los solicitantes de las salidas. Puedes ejecutar `flask --app app seed` dos veces para comprobar que el administrador, el almacén principal, las seis unidades básicas, los dos frentes, los tres proveedores y los dos productos de demostración se crean una sola vez.

Las pruebas rápidas se ejecutan con `python -m pytest` desde `backend/`. Para incluir las pruebas de integración, apunta la configuración a una base de PostgreSQL 18 dedicada a pruebas y aplica las migraciones. Luego ejecuta lo siguiente desde `backend/`.

```powershell
$env:VOZSTOCK_TEST_POSTGRES = "1"
python -m pytest --cov=app.services --cov-fail-under=70
```

Desde `frontend/`, ejecuta `npm run build` para comprobar la compilación.

## Probar los movimientos

Entra con una cuenta de administrador o almacenero. Para los ejemplos, usa **Cable THW 14 AWG** y **Almacén principal**. Cada rollo equivale a 100 metros.

1. **MOV-01 · Ingreso.** Abre **Ingresos**, elige el producto y registra dos rollos con un proveedor y costo. Verifica que la confirmación muestre un código `ING-`, 200 metros en unidad base y un aumento de 200 metros en el stock.
2. **MOV-02 · Datos contables.** Registra dos unidades a costo unitario `7.50`. Verifica que el costo total sea `15`. Repite el número de factura con el mismo proveedor y elige **Confirmar y registrar** si corresponde. El sistema calcula el costo promedio ponderado por unidad base en cada ingreso.
3. **MOV-03 · Salida.** Abre **Salidas**, selecciona un frente activo y escribe el solicitante. Registra una cantidad dentro del stock disponible. Verifica el código `SAL-` y el saldo resultante.
4. **MOV-04 · Bloqueo.** Intenta despachar más del stock disponible. El formulario mostrará cuánto queda en unidad base y su equivalente en la unidad que elegiste. La prueba `test_dos_salidas_simultaneas_solo_permiten_una` usa dos hilos contra PostgreSQL para verificar el bloqueo.

La cantidad en unidad base se guarda con el movimiento. Debe poder representarse exactamente con los dos decimales del saldo. Cuando se pide el detalle, el stock resultante corresponde al momento del registro. El equivalente disponible para una salida se expresa con dos decimales sin redondear hacia arriba.

## API de movimientos

Los endpoints de esta tabla requieren el rol **Administrador** o **Almacenero**.

| Método | Ruta | Datos |
| --- | --- | --- |
| POST | `/api/ingresos` | `id_material`, `id_almacen`, `id_unidad`, `cantidad`, `id_proveedor` y `costo_unitario`. Admite `nro_factura` y `confirmar`. |
| POST | `/api/salidas` | `id_material`, `id_almacen`, `id_unidad`, `cantidad`, `id_frente` y `solicitante`. Admite `motivo`. |
| GET | `/api/movimientos/<id>` | Detalle, código legible y stock resultante del movimiento. |
| GET | `/api/materiales/<id>/stock?almacen=` | Stock disponible para el producto y almacén indicado. |
| GET | `/api/materiales/<id>/unidades` | Unidad base y unidades con conversión configurada. |

Los identificadores del cuerpo JSON son enteros. Puedes enviar las cantidades y costos como cadenas decimales. Si recibes `FACTURA_DUPLICADA`, repite el ingreso con `"confirmar": true` después de comprobar la factura. Ante `STOCK_INSUFICIENTE`, usa `stock_actual` y `stock_unidad_solicitada` para mostrar el saldo disponible.

## Reportes y valorización

| Método | Ruta | Roles |
| --- | --- | --- |
| GET | `/api/reportes/inventario?q=&categoria=&stock_bajo=` | Ingeniero residente, administrador |
| GET | `/api/reportes/kardex/<id_material>?almacen=&desde=&hasta=` | Ingeniero residente, administrador |
| GET | `/api/reportes/kardex/<id_material>/excel?almacen=&desde=&hasta=` | Ingeniero residente, administrador |
| GET | `/api/reportes/valorizacion?categoria=` | Gerencia, administrador |

Las fechas se reciben en formato `AAAA-MM-DD` e incluyen ambos días según la hora de Lima. El Kardex usa cantidades en unidad base y excluye movimientos anulados. Para la valorización, un costo sin registrar aporta cero. Al filtrar una categoría, su participación sigue referida al total general.

- **DASH-02.** Como ingeniero o administrador, abre **Inventario**, busca un SKU y marca **Solo stock bajo**. Usa **Actualizar** o espera 30 segundos para refrescar.
- **DASH-01.** Desde **Kardex**, elige un producto, almacén y periodo. Comprueba el saldo inicial y descarga el Excel con los mismos filtros.
- **DASH-03.** Como gerencia o administrador, abre **Dashboard** y filtra una categoría para ver su valor en soles y su participación.

## Entorno de pruebas con Compose

Copia `.env.pruebas.example` a `.env.pruebas` y asigna valores propios a `POSTGRES_PASSWORD`, `JWT_SECRET_KEY`, `ADMIN_CONTRASENA` y `DEMO_CONTRASENA`. En este entorno, nginx sirve la web y reenvía `/api` a Gunicorn. La API aplica las migraciones durante el arranque.

```powershell
docker compose -p vozstock-release --env-file .env.pruebas -f compose.pruebas.yaml up -d --build --wait
docker compose -p vozstock-release --env-file .env.pruebas -f compose.pruebas.yaml exec api flask --app app seed-demo
```

Abre la web en el puerto configurado. El comando crea 20 productos, 320 ingresos y salidas en total durante ocho semanas, y estas tres cuentas. Las tres usan la contraseña `DEMO_CONTRASENA`. [Entorno de pruebas en el puerto 8080](http://127.0.0.1:8080/)

| Rol | Correo |
| --- | --- |
| Almacenero | `almacenero.demo@vozstock.test` |
| Ingeniero residente | `ingeniero.demo@vozstock.test` |
| Gerencia | `gerencia.demo@vozstock.test` |

Para ejecutar Playwright contra el Compose de pruebas, instala Chromium desde `frontend/`. El comando de Node lee las credenciales de la configuración de pruebas. Si cambiaste el puerto, exporta `PLAYWRIGHT_BASE_URL` con la URL correspondiente.

```powershell
cd frontend
npm ci
npx playwright install chromium
node --env-file=../.env.pruebas ./node_modules/@playwright/test/cli.js test
```

## Rendimiento del Release 01

Para repetir la medición, usa `.env.pruebas` con el servicio de base de datos del Compose de desarrollo y un proyecto separado. `POSTGRES_PORT` define el puerto publicado para esta prueba. Ejecuta los comandos de Flask y pytest desde `backend/`, con las dependencias de desarrollo instaladas.

```powershell
docker compose -p vozstock-benchmark --env-file .env.pruebas -f compose.yaml up -d --wait
cd backend
python -m dotenv -f ../.env.pruebas run -- flask --app app db upgrade
python -m dotenv -f ../.env.pruebas run -- flask --app app seed-demo --movimientos 5000
$env:VOZSTOCK_TEST_RENDIMIENTO = "1"
python -m dotenv -f ../.env.pruebas run -- python -m pytest -q -s tests/test_rendimiento_reportes.py
```

Medición local con PostgreSQL 18, Python 3.12 y Docker Desktop configurado con 8 CPU y 3,45 GiB de RAM. El cliente de Flask midió cinco solicitudes por reporte, incluida la consulta y la serialización. La base tenía 5 000 movimientos de demostración, con 250 en el Kardex del producto medido.

| Reporte | Tiempo máximo | Límite |
| --- | --- | --- |
| Kardex | 34,7 ms | 3 s |
| Inventario | 17,8 ms | 3 s |
| Valorización | 33,8 ms | 3 s |

Consulta el [manual de usuario](MANUAL_USUARIO.md) y las [notas de la versión](RELEASE_NOTES.md).

## Arquitectura por capas

- `backend/app/controllers/` recibe peticiones, valida su formato y llama a los servicios.
- `backend/app/services/` centraliza las reglas de negocio, incluida la conversión a la unidad base.
- `backend/app/repositories/` realiza consultas y escrituras con SQLAlchemy.
- `backend/app/models/` define el esquema relacional. `backend/migrations/` contiene su historial.
- `backend/app/schemas/` valida entradas y serializa respuestas. `backend/app/utils/` agrupa utilidades compartidas.
- `frontend/src/` contiene las páginas, el contexto de autenticación, un cliente de API y selectores reutilizables.

El backend verifica los permisos, aplica las reglas de negocio y realiza todas las escrituras en PostgreSQL.

## API del catálogo

| Método | Ruta | Acceso |
| --- | --- | --- |
| POST | `/api/auth/login` | Público |
| GET | `/api/auth/me` | Autenticado |
| GET | `/api/frentes?activos=true` | Autenticado |
| GET | `/api/proveedores?q=` | Autenticado |
| GET | `/api/materiales?q=&categoria=` | Autenticado |
| GET | `/api/unidades` y `/api/almacenes` | Autenticado |
| GET | `/api/materiales/<id>/conversiones` | Autenticado |
| GET | `/api/materiales/<id>/convertir?unidad=&cantidad=` | Autenticado |
| POST | `/api/frentes` y `/api/proveedores` | Administrador |
| PUT, DELETE | `/api/frentes/<id>` y `/api/proveedores/<id>` | Administrador |
| PATCH | `/api/frentes/<id>/desactivar` | Administrador |
| POST, PUT | `/api/materiales` | Administrador o almacenero |
| PUT | `/api/materiales/<id>` | Administrador o almacenero |
| POST | `/api/materiales/<id>/conversiones` | Administrador |
| DELETE | `/api/materiales/<id>/conversiones/<id_conversion>` | Administrador |

Para editar con `PUT` en una ruta de colección, envía el identificador en el JSON junto con los campos de edición. `DELETE /api/proveedores` y `DELETE /api/materiales/<id>/conversiones` también aceptan el identificador del registro que se va a eliminar en el JSON.

Usa el identificador numérico de la unidad en `unidad`. La API devuelve `cantidad_base` como cadena decimal. Un conflicto `POSIBLE_DUPLICADO` devuelve `similares` con los SKU y nombres encontrados. Si el usuario confirma que el producto es distinto, repite el envío con `"confirmar": true`.
