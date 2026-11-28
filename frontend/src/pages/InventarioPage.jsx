import { useState } from 'react'
import { EstadoConsulta } from '../components/Mensajes.jsx'
import { conFiltros } from '../services/api.js'
import { useConsulta } from '../services/useConsulta.js'

export function InventarioPage() {
  const [q, setQ] = useState('')
  const [categoria, setCategoria] = useState('')
  const [stockBajo, setStockBajo] = useState(false)
  const consulta = useConsulta(conFiltros('/reportes/inventario', { q, categoria, stock_bajo: stockBajo }), {
    intervalo: 30000,
  })

  return (
    <>
      <div className="encabezado-reporte">
        <h1>Inventario</h1>
        <button type="button" className="boton-secundario" onClick={consulta.recargar}>Actualizar</button>
      </div>
      <section className="panel">
        <div className="filtros filtros-reporte">
          <label>Buscar por nombre o SKU
            <input type="search" maxLength={150} value={q} onChange={(evento) => setQ(evento.target.value)} />
          </label>
          <label>Categoría
            <input type="search" maxLength={60} value={categoria} onChange={(evento) => setCategoria(evento.target.value)} />
          </label>
          <label className="casilla"><input type="checkbox" checked={stockBajo} onChange={(evento) => setStockBajo(evento.target.checked)} /> Solo stock bajo</label>
        </div>
        <EstadoConsulta consulta={consulta} vacio="No se encontraron productos." />
        {consulta.datos?.length > 0 && (
          <div className="tabla-scroll" tabIndex={0} role="region" aria-label="Tabla de inventario">
            <table aria-label="Inventario">
              <thead><tr><th>Producto</th><th>Categoría</th><th>Por almacén</th><th>Stock total</th><th>Mínimo</th></tr></thead>
              <tbody>
                {consulta.datos.map((producto) => (
                  <tr key={producto.id_material} className={producto.stock_bajo ? 'fila-stock-bajo' : undefined}>
                    <td><strong>{producto.nombre}</strong><small>{producto.sku}</small></td>
                    <td>{producto.categoria ?? '—'}</td>
                    <td>
                      <ul className="saldos-almacen">
                        {producto.almacenes.map((almacen) => (
                          <li key={almacen.id_almacen}>{almacen.nombre} · {almacen.cantidad} {producto.unidad_base}</li>
                        ))}
                      </ul>
                    </td>
                    <td>
                      {producto.stock_total} {producto.unidad_base}
                      {producto.stock_bajo && <small className="indicador-stock-bajo">Stock bajo</small>}
                    </td>
                    <td>{producto.stock_minimo == null ? '—' : `${producto.stock_minimo} ${producto.unidad_base ?? ''}`}</td>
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
