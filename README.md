# Ing_Software_VozStock

VozStock es un sistema de control de inventario para almacenes de obra. Esta entrega prepara la infraestructura del Sprint 1 con PostgreSQL 18, Flask y una base de React con Vite.

## Requisitos

- Docker con Compose.
- Python 3.12 o posterior.
- Node.js 20.19 o posterior en la rama 20, o Node.js 22.12 o posterior.

## Iniciar el entorno

Desde la raíz del repositorio, copia la configuración de ejemplo.

```powershell
Copy-Item .env.example .env
```

En Linux o macOS, usa `cp .env.example .env`. Rellena `POSTGRES_PASSWORD` y `ADMIN_CONTRASENA` con contraseñas propias. Ajusta `ADMIN_NOMBRE` y `ADMIN_CORREO` para identificar al administrador inicial. Guarda las credenciales únicamente en tu `.env` local.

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

En otra terminal, abre la raíz del repositorio y ejecuta los siguientes comandos.

```powershell
cd frontend
npm install
npm run dev
```

Abre [VozStock en el navegador](http://localhost:5173/). Vite redirige las llamadas a `/api` al backend local.

## Verificar la infraestructura

- Desde `backend/`, ejecuta `flask --app app db current`. Debe mostrar la revisión `0001 (head)`.
- Ejecuta `flask --app app seed` dos veces. El comando puede repetirse y conserva los registros existentes.
- Desde `backend/`, ejecuta `python -m pytest`.
- Desde `frontend/`, ejecuta `npm run build`.

El esquema inicial crea las 11 tablas de la versión 1. El seed crea un administrador con contraseña hasheada y registra las unidades unidad, metro, rollo, caja, bolsa y kg.

## Arquitectura por capas

- `backend/app/controllers/` recibe las peticiones y valida su formato antes de llamar a los servicios.
- `backend/app/services/` centraliza las reglas de negocio.
- `backend/app/repositories/` concentra el acceso a datos con SQLAlchemy.
- `backend/app/models/` define el esquema relacional. `backend/migrations/` contiene su historial.
- `backend/app/schemas/` valida las entradas. `backend/app/utils/` agrupa utilidades compartidas.
- `frontend/src/` contiene las páginas y componentes y reserva directorios para el cliente de la API y el contexto de autenticación.

El backend aplica las reglas de negocio y realiza todas las escrituras en PostgreSQL.

## Endpoints previstos para el Sprint 1

| Método | Ruta | Historia |
| --- | --- | --- |
| POST | `/api/auth/login` | Inicio de sesión |
| GET | `/api/auth/me` | Inicio de sesión |
| POST | `/api/auth/recuperar` | Recuperación de contraseña |
| POST | `/api/auth/restablecer` | Recuperación de contraseña |
| GET, POST | `/api/usuarios` | Gestión de usuarios y roles |
| PATCH | `/api/usuarios/<id>` | Gestión de usuarios y roles |
| GET, POST | `/api/unidades` | Gestión de unidades de medida |
| PUT, DELETE | `/api/unidades/<id>` | Gestión de unidades de medida |
