import { useState } from 'react'
import { EstadoConsulta, MensajeError } from '../components/Mensajes.jsx'
import { SelectorMaterial } from '../components/Selectores.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { conFiltros } from '../services/api.js'
import { useConsulta } from '../services/useConsulta.js'
import { useOperacion } from '../services/useOperacion.js'

const FECHA = new Intl.DateTimeFormat('es-PE', {
  dateStyle: 'short', timeStyle: 'medium', timeZone: 'America/Lima',
})

function detalle(fila) {
  if (!fila.detalle) return '—'
  const { proveedor, factura, frente, solicitante } = fila.detalle
  return [proveedor, factura && `Factura ${factura}`, frente, solicitante].filter(Boolean).join(' · ') || '—'
}

export function KardexPage() {
  const { api } = useAuth()
  const [producto, setProducto] = useState('')
  const [filtros, setFiltros] = useState({ almacen: '', desde: '', hasta: '' })
  const productos = useConsulta('/materiales')
  const almacenes = useConsulta('/almacenes')
  const ruta = producto ? `/reportes/kardex/${producto}` : null
  const consulta = useConsulta(ruta && conFiltros(ruta, filtros))
  const exportacion = useOperacion()

  function cambiar(evento) {
    const { name, value } = evento.target
    exportacion.limpiarError()
    setFiltros((anterior) => ({ ...anterior, [name]: value }))
  }

  function exportar() {
    exportacion.ejecutar(async () => {
      const excel = await api(conFiltros(`${ruta}/excel`, filtros), { archivo: true })
      const url = URL.createObjectURL(excel)
      const enlace = document.createElement('a')
      enlace.href = url
      enlace.download = `kardex-${producto}.xlsx`
      enlace.click()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    })
  }

  const unidad = consulta.datos?.unidad_base ?? ''
  const filas = consulta.datos?.filas ?? []
  const cantidad = (valor) => valor == null ? '—' : `${valor} ${unidad}`

  return (
    <>
      <div className="encabezado-reporte">
        <h1>Kardex</h1>
        <button type="button" disabled={!consulta.datos || exportacion.ocupado} onClick={exportar}>Exportar a Excel</button>
      </div>
      <section className="panel">
        <div className="filtros filtros-reporte">
          <label>Producto <SelectorMaterial opciones={productos.datos ?? []} value={producto} onChange={(e) => {
            exportacion.limpiarError()
            setProducto(e.target.value)
          }} /></label>
          <label>Almacén
            <select name="almacen" value={filtros.almacen} onChange={cambiar}>
              <option value="">Todos los almacenes</option>
              {almacenes.datos?.map((item) => <option key={item.id_almacen} value={item.id_almacen}>{item.nombre}</option>)}
            </select>
          </label>
          <label>Desde <input name="desde" type="date" value={filtros.desde} onChange={cambiar} /></label>
          <label>Hasta <input name="hasta" type="date" value={filtros.hasta} onChange={cambiar} /></label>
        </div>
        <MensajeError>{productos.error || almacenes.error || exportacion.error?.message}</MensajeError>
        <EstadoConsulta consulta={consulta} />
        {consulta.datos && filas.length === 0 && <p className="secundario">No existen registros para este producto y los filtros seleccionados.</p>}
        {filas.length > 0 && (
          <div className="tabla-scroll" tabIndex={0} role="region" aria-label="Tabla de Kardex">
            <table aria-label="Kardex">
              <thead><tr><th>Fecha y hora</th><th>Código</th><th>Tipo</th><th>Entrada</th><th>Salida</th><th>Saldo</th><th>Usuario</th><th>Detalle</th></tr></thead>
              <tbody>
                {filas.map((fila) => (
                  <tr key={fila.id_movimiento ?? 'saldo-inicial'}>
                    <td>{fila.fecha_hora ? FECHA.format(new Date(fila.fecha_hora)) : '—'}</td>
                    <td>{fila.codigo ?? '—'}</td>
                    <td>{fila.tipo === 'SALDO_INICIAL' ? 'Saldo inicial' : fila.tipo === 'INGRESO' ? 'Ingreso' : 'Salida'}</td>
                    <td>{cantidad(fila.entrada)}</td>
                    <td>{cantidad(fila.salida)}</td>
                    <td>{cantidad(fila.saldo)}</td>
                    <td>{fila.usuario ?? '—'}</td>
                    <td>{detalle(fila)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  )
}
