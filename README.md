# Ing_Software_VozStock

VozStock es un sistema de control de inventario para almacenes de obra. El Sprint 2 incorpora un catálogo maestro de productos, proveedores, frentes de obra y conversiones de unidades.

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

`flask --app app db current` debe mostrar la revisión `0002 (head)`. Puedes ejecutar `flask --app app seed` dos veces para comprobar que el administrador, el almacén principal, las seis unidades básicas, los dos frentes, los tres proveedores y los dos productos de demostración se crean una sola vez.

Las pruebas rápidas se ejecutan con `python -m pytest` desde `backend/`. Para incluir las pruebas de integración, apunta la configuración a una base de PostgreSQL 18 dedicada a pruebas y aplica las migraciones. Luego ejecuta lo siguiente desde `backend/`.

```powershell
$env:VOZSTOCK_TEST_POSTGRES = "1"
python -m pytest --cov=app.services
```

Desde `frontend/`, ejecuta `npm run build` para comprobar la compilación.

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
