import { expect, test } from '@playwright/test'

const PRODUCTO = 'Cemento Portland tipo I · VZ-DEMO-01'
const PROVEEDOR = 'Suministros de Obra Demo S.A.C.'
const demo = process.env.DEMO_CONTRASENA

async function iniciarSesion(page, correo, contrasena = demo) {
  if (!correo || !contrasena) throw new Error('Configura las credenciales de la base de pruebas.')
  await page.goto('/login')
  await page.getByLabel('Correo').fill(correo)
  await page.getByLabel('Contraseña').fill(contrasena)
  await page.getByRole('button', { name: 'Ingresar', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Productos', exact: true })).toBeVisible()
}

async function seleccionarProducto(page) {
  await page.locator('select[name="id_material"]').selectOption({ label: PRODUCTO })
  await page.locator('select[name="id_almacen"]').selectOption({ label: 'Almacén principal' })
}

test('el almacenero registra un ingreso y una salida', async ({ page }) => {
  await iniciarSesion(page, 'almacenero.demo@vozstock.test')
  await page.getByRole('link', { name: 'Ingresos', exact: true }).click()
  await seleccionarProducto(page)
  await page.getByLabel('Cantidad', { exact: true }).fill('2')
  await page.locator('select[name="id_proveedor"]').selectOption({ label: PROVEEDOR })
  await page.getByLabel('Costo unitario').fill('7.25')
  await page.getByLabel('Número de factura').fill(`E2E-${Date.now()}`)
  await page.getByRole('button', { name: 'Registrar ingreso', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Ingreso registrado', exact: true })).toBeVisible()
  await expect(page.getByRole('heading', { name: /^ING-\d{6,}$/ })).toBeVisible()
  await expect(page.getByText('14.5', { exact: true })).toBeVisible()

  await page.getByRole('link', { name: 'Salidas', exact: true }).click()
  await seleccionarProducto(page)
  await page.getByLabel('Cantidad', { exact: true }).fill('2')
  await page.locator('select[name="id_frente"]').selectOption({ label: 'Frente A' })
  await page.getByLabel('Solicitante').fill('Cuadrilla E2E')
  await page.getByRole('button', { name: 'Registrar salida', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Salida registrada', exact: true })).toBeVisible()
  await expect(page.getByRole('heading', { name: /^SAL-\d{6,}$/ })).toBeVisible()
})

test('el ingeniero consulta inventario, refresco automático, Kardex y Excel', async ({ page }) => {
  await page.clock.install()
  await iniciarSesion(page, 'ingeniero.demo@vozstock.test')
  await page.getByRole('link', { name: 'Inventario', exact: true }).click()
  await page.getByLabel('Buscar por nombre o SKU').fill('VZ-DEMO-01')
  const fila = page.getByRole('row').filter({ hasText: 'VZ-DEMO-01' })
  await expect(fila).toContainText('Stock bajo')
  await page.getByLabel('Solo stock bajo').check()
  await expect(fila).toBeVisible()

  const actualizar = () => page.waitForResponse((respuesta) =>
    respuesta.url().includes('/api/reportes/inventario?') && respuesta.status() === 200)
  await Promise.all([actualizar(), page.getByRole('button', { name: 'Actualizar', exact: true }).click()])
  await Promise.all([actualizar(), page.clock.fastForward(30001)])

  await page.getByRole('link', { name: 'Kardex', exact: true }).click()
  await page.locator('main select').first().selectOption({ label: PRODUCTO })
  const kardex = page.getByRole('table', { name: 'Kardex', exact: true })
  await expect(kardex.getByText(/^ING-/).first()).toBeVisible()
  await expect(kardex.getByText(/^SAL-/).first()).toBeVisible()
  const descarga = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Exportar a Excel', exact: true }).click()
  expect((await descarga).suggestedFilename()).toMatch(/^kardex-\d+\.xlsx$/)
})

test('gerencia ve la valorización y el ingeniero recibe 403', async ({ page }) => {
  await iniciarSesion(page, 'gerencia.demo@vozstock.test')
  await page.getByRole('link', { name: 'Dashboard', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Dashboard de valorización' })).toBeVisible()
  await expect(page.getByText('Valor total', { exact: true })).toBeVisible()
  await expect(page.getByRole('table', { name: 'Valor por categoría', exact: true })).toBeVisible()
  await page.getByRole('combobox').selectOption({ label: 'Cementos y agregados' })
  await expect(page.getByText('Valor de la categoría', { exact: true })).toBeVisible()
  await expect(page.getByText(/% del total/)).toBeVisible()

  await page.getByRole('button', { name: 'Salir', exact: true }).click()
  await iniciarSesion(page, 'ingeniero.demo@vozstock.test')
  await expect(page.getByRole('link', { name: 'Dashboard', exact: true })).toHaveCount(0)
  await page.goto('/valorizacion')
  await expect(page.getByRole('heading', { name: 'Productos', exact: true })).toBeVisible()
  const token = await page.evaluate(() => sessionStorage.getItem('vozstock.sesion'))
  const respuesta = await page.request.get('/api/reportes/valorizacion', {
    headers: { Authorization: `Bearer ${token}` },
  })
  expect(respuesta.status()).toBe(403)
  expect((await respuesta.json()).codigo).toBe('ROL_INSUFICIENTE')
})

test('las pantallas de administración caben en móvil y escritorio', async ({ page }) => {
  await iniciarSesion(page, process.env.ADMIN_CORREO, process.env.ADMIN_CONTRASENA)
  const paginas = [
    ['/productos', 'Productos'], ['/proveedores', 'Proveedores'], ['/frentes', 'Frentes de obra'],
    ['/conversiones', 'Conversiones'], ['/ingresos/nuevo', 'Registrar ingreso'],
    ['/salidas/nueva', 'Registrar salida'], ['/inventario', 'Inventario'], ['/kardex', 'Kardex'],
    ['/valorizacion', 'Dashboard de valorización'],
  ]
  for (const width of [390, 1366]) {
    await page.setViewportSize({ width, height: 850 })
    for (const [ruta, titulo] of paginas) {
      await page.goto(ruta)
      await expect(page.getByRole('heading', { name: titulo, exact: true })).toBeVisible()
      await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    }
  }
})
