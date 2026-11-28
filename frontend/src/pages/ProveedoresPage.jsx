import { useState } from 'react'
import { EstadoConsulta, MensajeError } from '../components/Mensajes.jsx'
import { ADMIN, useAuth } from '../context/AuthContext.jsx'
import { conFiltros } from '../services/api.js'
import { useConsulta } from '../services/useConsulta.js'
import { useOperacion } from '../services/useOperacion.js'

const VACIO = { ruc: '', razon_social: '' }

export function ProveedoresPage() {
  const { usuario, api } = useAuth()
  const puedeEditar = usuario.rol === ADMIN
  const [q, setQ] = useState('')
  const [idProveedor, setIdProveedor] = useState(null)
  const [formulario, setFormulario] = useState(VACIO)
  const consulta = useConsulta(conFiltros('/proveedores', { q }))
  const operacion = useOperacion()

  function editar(proveedor) {
    operacion.limpiarError()
    setIdProveedor(proveedor?.id_proveedor ?? null)
    setFormulario(proveedor ? { ruc: proveedor.ruc, razon_social: proveedor.razon_social } : VACIO)
  }

  function cambiar(evento) {
    const { name, value } = evento.target
    setFormulario((anterior) => ({ ...anterior, [name]: value }))
  }

  function guardar(evento) {
    evento.preventDefault()
    operacion.ejecutar(async () => {
      const ruta = idProveedor ? `/proveedores/${idProveedor}` : '/proveedores'
      await api(ruta, { metodo: idProveedor ? 'PUT' : 'POST', datos: formulario })
      editar(null)
      consulta.recargar()
    })
  }

  function eliminar(proveedor) {
    if (!window.confirm('¿Eliminar este proveedor?')) return
    operacion.ejecutar(async () => {
      await api(`/proveedores/${proveedor.id_proveedor}`, { metodo: 'DELETE' })
      if (idProveedor === proveedor.id_proveedor) editar(null)
      consulta.recargar()
    })
  }

  return (
    <>
      <h1>Proveedores</h1>
      <MensajeError>{operacion.error?.message}</MensajeError>
      <div className={puedeEditar ? 'columnas' : ''}>
        <section className="panel">
          <label className="filtro">Buscar por razón social o RUC
            <input type="search" maxLength={150} value={q} onChange={(e) => setQ(e.target.value)} />
          </label>
          <EstadoConsulta consulta={consulta} vacio="No se encontraron proveedores." />
          {consulta.datos?.length > 0 && (
            <div className="tabla-scroll">
              <table aria-label="Proveedores">
                <thead><tr><th>Razón social</th><th>RUC</th>{puedeEditar && <th>Acciones</th>}</tr></thead>
                <tbody>
                  {consulta.datos.map((proveedor) => (
                    <tr key={proveedor.id_proveedor}>
                      <td>{proveedor.razon_social}</td>
                      <td>{proveedor.ruc}</td>
                      {puedeEditar && (
                        <td><div className="acciones">
                          <button type="button" className="boton-secundario" onClick={() => editar(proveedor)} disabled={operacion.ocupado}>Editar</button>
                          <button type="button" className="boton-peligro" onClick={() => eliminar(proveedor)} disabled={operacion.ocupado}>Eliminar</button>
                        </div></td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
        {puedeEditar && (
          <section className="panel">
            <h2>{idProveedor ? 'Editar proveedor' : 'Nuevo proveedor'}</h2>
            <form className="formulario" onSubmit={guardar}>
              <fieldset disabled={operacion.ocupado}>
                <label>Razón social <input name="razon_social" maxLength={150} value={formulario.razon_social} onChange={cambiar} required /></label>
                <label>RUC <input name="ruc" inputMode="numeric" minLength={11} maxLength={11} value={formulario.ruc} onChange={cambiar} required /></label>
                <div className="acciones">
                  <button>Guardar</button>
                  {idProveedor && <button type="button" className="boton-secundario" onClick={() => editar(null)}>Cancelar</button>}
                </div>
              </fieldset>
            </form>
          </section>
        )}
      </div>
    </>
  )
}
