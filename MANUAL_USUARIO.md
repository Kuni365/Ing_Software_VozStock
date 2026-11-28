# Manual de usuario · VozStock 1.0.0

Inicia sesión con tu correo y contraseña. El menú muestra las operaciones disponibles para tu rol. En el entorno de pruebas, las cuentas y la puesta en marcha están documentadas en [el README](README.md).

## Administrador

- En **Productos**, puedes registrar o editar el SKU, nombre, categoría, unidad base y mínimo. Si aparece una advertencia de similitud, revisa las coincidencias antes de confirmar.
- En **Proveedores**, registra la razón social y el RUC. En **Frentes de obra**, puedes registrar, editar o desactivar un frente. Usa la desactivación cuando existan salidas asociadas.
- En **Conversiones**, elige el producto y registra cuántas unidades base contiene la unidad mayor. Usa la vista previa para verificar el factor.
- Tu menú incluye ingresos, salidas, inventario, Kardex y el dashboard.

## Almacenero

1. En **Ingresos**, elige el producto, almacén, cantidad, unidad y proveedor. Registra el costo y, si corresponde, el número de factura. Verifica el total y el equivalente en unidad base. Si el sistema detecta una factura repetida, confirma solo después de comprobarla.
2. En **Salidas**, elige el producto y almacén. Revisa el saldo, indica cantidad y unidad, y selecciona un frente activo. Completa el solicitante y, si corresponde, el motivo.
3. Al guardar, conserva el código **ING** o **SAL** de la confirmación. Si el saldo es insuficiente, el formulario indica la cantidad disponible.

## Ingeniero residente

- En **Inventario**, busca por nombre o SKU y filtra por categoría. Activa **Solo stock bajo** para ver productos cuyo saldo es igual o menor al mínimo. La pantalla se actualiza cada 30 segundos y también puedes pulsar **Actualizar**.
- En **Kardex**, selecciona el producto y, si corresponde, el almacén y el rango de fechas. El saldo inicial resume lo ocurrido antes del inicio del periodo. Usa **Exportar a Excel** para descargar la misma consulta.

## Gerencia

En **Dashboard**, consulta el valor total en soles y los indicadores de productos con stock y stock bajo. La tabla y el gráfico muestran el valor y participación por categoría. Si filtras una categoría, su participación indica cuánto representa sobre el inventario completo.
