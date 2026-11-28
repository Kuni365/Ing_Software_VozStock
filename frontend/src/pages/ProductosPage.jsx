import { useState } from 'react'
import { EstadoConsulta, MensajeError } from '../components/Mensajes.jsx'
import { SelectorUnidad } from '../components/Selectores.jsx'
import { ADMIN, ALMACENERO, useAuth } from '../context/AuthContext.jsx'
import { conFiltros } from '../services/api.js'
import { useConsulta } from '../services/useConsulta.js'
import { useOperacion } from '../services/useOperacion.js'

function ProductoForm({ producto, unidades, onCancelar, onGuardado }) {
  const { api } = useAuth()
  const almacenes = useConsulta(producto ? null : '/almacenes')
  const operacion = useOperacion()

  function guardar(formulario, confirmar) {
    const campos = Object.fromEntries(new FormData(formulario))
    const datos = {
      ...campos,
      id_unidad_base: Number(campos.id_unidad_base),
      marca: campos.marca || null,
      confirmar,
    }
    if (!producto) datos.id_almacen = Number(campos.id_almacen)
    operacion.ejecutar(async () => {
      const ruta = producto ? `/materiales/${producto.id_material}` : '/materiales'
      await api(ruta, { metodo: producto ? 'PUT' : 'POST', datos })
      formulario.reset()
      onGuardado()
    })
  }

  const duplicado = operacion.error?.codigo === 'POSIBLE_DUPLICADO' ? operacion.error : null

  return (
    <section className="panel">
      <h2>{producto ? 'Editar producto' : 'Nuevo producto'}</h2>
      <form className="formulario" onChange={operacion.limpiarError} onSubmit={(evento) => {
        evento.preventDefault()
        guardar(evento.currentTarget, false)
      }}>
        <fieldset disabled={operacion.ocupado}>
          <label>SKU <input name="sku" maxLength={30} defaultValue={producto?.sku} autoFocus={Boolean(producto)} required /></label>
          <label>Nombre <input name="nombre" maxLength={100} defaultValue={producto?.nombre} required /></label>
          <label>Marca <input name="marca" maxLength={60} defaultValue={producto?.marca ?? ''} /></label>
          <label>Categoría <input name="categoria" maxLength={60} defaultValue={producto?.categoria ?? ''} required /></label>
          <label>Unidad base
            <SelectorUnidad name="id_unidad_base" opciones={unidades} defaultValue={producto?.id_unidad_base ?? ''} required />
          </label>
          <label>Stock mínimo
            <input name="stock_minimo" type="number" min="0" max="9999999999.99" step="0.01" defaultValue={producto?.stock_minimo ?? '0'} required />
          </label>
          {!producto && (
            <>
              <label>Almacén inicial
                <select name="id_almacen" required>
                  <option value="">Selecciona un almacén</option>
                  {almacenes.datos?.map((almacen) => (
                    <option key={almacen.id_almacen} value={almacen.id_almacen}>{almacen.nombre}</option>
                  ))}
                </select>
              </label>
              <EstadoConsulta consulta={almacenes} vacio="No hay almacenes disponibles." />
            </>
          )}
          {duplicado ? (
            <div className="mensaje mensaje-aviso" role="alert">
              <strong>Posible duplicado</strong>
              <p>{duplicado.message}</p>
              <ul>
                {duplicado.respuesta.similares.map((item) => (
                  <li key={item.id_material}>{item.nombre} · {item.sku}</li>
                ))}
              </ul>
              <button type="button" onClick={(evento) => guardar(evento.currentTarget.form, true)}>
                Confirmar y guardar
              </button>
            </div>
          ) : <MensajeError>{operacion.error?.message}</MensajeError>}
          <div className="acciones">
            <button>Guardar</button>
            {producto && <button type="button" className="boton-secundario" onClick={onCancelar}>Cancelar</button>}
          </div>
        </fieldset>
      </form>
    </section>
  )
}

export function ProductosPage() {
  const { usuario } = useAuth()
  const puedeEditar = [ADMIN, ALMACENERO].includes(usuario.rol)
  const [q, setQ] = useState('')
  const [categoria, setCategoria] = useState('')
  const [producto, setProducto] = useState(null)
  const consulta = useConsulta(conFiltros('/materiales', { q, categoria }))
  const unidades = useConsulta('/unidades')
  const opciones = unidades.datos ?? []

  return (
    <>
      <h1>Productos</h1>
      <MensajeError>{unidades.error}</MensajeError>
      <div className={puedeEditar ? 'columnas' : ''}>
        <section className="panel">
          <div className="filtros">
            <label>Buscar por nombre o SKU
              <input type="search" maxLength={150} value={q} onChange={(e) => setQ(e.target.value)} />
            </label>
            <label>Categoría
              <input type="search" maxLength={60} value={categoria} onChange={(e) => setCategoria(e.target.value)} />
            </label>
          </div>
          <EstadoConsulta consulta={consulta} vacio="No se encontraron productos." />
          {consulta.datos?.length > 0 && (
            <div className="tabla-scroll">
              <table aria-label="Productos">
                <thead><tr><th>Producto</th><th>Categoría</th><th>Unidad base</th><th>Stock mínimo</th>{puedeEditar && <th>Acciones</th>}</tr></thead>
                <tbody>
                  {consulta.datos.map((item) => (
                    <tr key={item.id_material}>
                      <td><strong>{item.nombre}</strong><small>{item.sku}</small></td>
                      <td>{item.categoria ?? '—'}</td>
                      <td>{opciones.find((unidad) => unidad.id_unidad === item.id_unidad_base)?.nombre ?? '—'}</td>
                      <td>{item.stock_minimo ?? '—'}</td>
                      {puedeEditar && <td><button type="button" className="boton-secundario" onClick={() => setProducto(item)}>Editar</button></td>}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
        {puedeEditar && unidades.datos && (
          <ProductoForm
            key={producto?.id_material ?? 'nuevo'}
            producto={producto}
            unidades={opciones}
            onCancelar={() => setProducto(null)}
            onGuardado={() => {
              setProducto(null)
              consulta.recargar()
            }}
          />
        )}
      </div>
    </>
  )
}
