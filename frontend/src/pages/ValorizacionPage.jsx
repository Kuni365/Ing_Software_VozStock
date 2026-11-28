import { useState } from 'react'
import { EstadoConsulta } from '../components/Mensajes.jsx'
import { conFiltros } from '../services/api.js'
import { useConsulta } from '../services/useConsulta.js'

function soles(valor) {
  const [entero, decimales] = valor.split('.')
  return `S/ ${entero.replace(/\B(?=(\d{3})+(?!\d))/g, ' ')}.${decimales}`
}

export function ValorizacionPage() {
  const [categoria, setCategoria] = useState('')
  const consulta = useConsulta(conFiltros('/reportes/valorizacion', { categoria }))
  const datos = consulta.datos

  return (
    <>
      <h1>Dashboard de valorización</h1>
      <section className="panel filtro-dashboard">
        <label>Categoría
          <select value={categoria} onChange={(evento) => setCategoria(evento.target.value)}>
            <option value="">Todas las categorías</option>
            {datos?.categorias_disponibles.map((nombre) => <option key={nombre}>{nombre}</option>)}
            {categoria && !datos?.categorias_disponibles.includes(categoria) && <option>{categoria}</option>}
          </select>
        </label>
      </section>
      <EstadoConsulta consulta={consulta} />
      {datos && (
        <>
          <dl className="indicadores-dashboard">
            <div className="panel">
              <dt>{categoria ? 'Valor de la categoría' : 'Valor total'}</dt>
              <dd>{soles(datos.valor_filtrado)}</dd>
              {categoria && <small>{datos.participacion_filtrada} % del total</small>}
            </div>
            <div className="panel"><dt>Productos con stock</dt><dd>{datos.productos_con_stock}</dd></div>
            <div className="panel"><dt>Productos con stock bajo</dt><dd>{datos.productos_stock_bajo}</dd></div>
          </dl>
          <section className="panel">
            <h2>Valor por categoría</h2>
            {datos.categorias.length === 0 ? <p>No hay registros para esta categoría.</p> : (
              <>
                <ul className="grafico-valorizacion" aria-label="Gráfico de participación por categoría">
                  {datos.categorias.map((fila) => (
                    <li key={fila.categoria ?? 'sin-categoria'}>
                      <span>{fila.categoria ?? 'Sin categoría'}</span>
                      <span className="pista-valorizacion" aria-hidden="true">
                        <span style={{ width: `${fila.participacion}%` }} />
                      </span>
                      <strong>{fila.participacion} %</strong>
                    </li>
                  ))}
                </ul>
                <div className="tabla-scroll" tabIndex={0} role="region" aria-label="Tabla de valorización">
                  <table aria-label="Valor por categoría">
                    <thead><tr><th>Categoría</th><th>Valor</th><th>Participación</th></tr></thead>
                    <tbody>
                      {datos.categorias.map((fila) => (
                        <tr key={fila.categoria ?? 'sin-categoria'}>
                          <td>{fila.categoria ?? 'Sin categoría'}</td>
                          <td>{soles(fila.valor)}</td><td>{fila.participacion} %</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}
          </section>
        </>
      )}
    </>
  )
}
