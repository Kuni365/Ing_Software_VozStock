# VozStock 1.0.0

## Funcionalidades

- Inicio de sesión y permisos para administrador, almacenero, ingeniero residente y gerencia.
- Catálogo de productos, proveedores, frentes de obra y conversiones a unidad base. El registro de productos advierte sobre nombres similares.
- Ingresos y salidas manuales con stock transaccional, costo promedio ponderado y códigos de confirmación ING y SAL.
- Inventario por almacén y total, con filtro de stock bajo y actualización cada 30 segundos.
- Kardex por producto, con filtros de almacén y fecha, saldo inicial y exportación a Excel.
- Dashboard de valorización en soles, con indicadores y participación por categoría.
- Entorno de pruebas con PostgreSQL 18, Gunicorn y nginx. El comando `flask seed-demo` genera ocho semanas de datos de obra.

## Base de datos

| Revisión | Cambios |
| --- | --- |
| `0001` | Esquema inicial de 11 tablas. |
| `0002` | Estado activo del frente, unicidad de conversiones por producto y unidad de origen, y extensiones `pg_trgm` y `unaccent`. |
| `0003` | Cantidad en unidad base, solicitante de la salida e índice por proveedor y factura. |
| `0004` | Índices para el Kardex y los filtros de almacén y categoría. |

Una base con movimientos anteriores a `0003` requiere recuperar sus cantidades base y solicitantes antes de aplicar esa revisión.

## Limitaciones conocidas

- La recuperación de contraseña, la gestión de usuarios y el alta, edición y baja de unidades de medida siguen pendientes.
- El saldo físico admite dos decimales. Una conversión que produzca una cantidad que el saldo no pueda almacenar con exactitud se rechaza.
- El registro del inventario es manual. La anulación y el extorno corresponden a una versión posterior.
