import { useState } from 'react'
import { EstadoConsulta, MensajeError } from '../components/Mensajes.jsx'
import { ADMIN, useAuth } from '../context/AuthContext.jsx'
import { conFiltros } from '../services/api.js'
import { useConsulta } from '../services/useConsulta.js'
import { useOperacion } from '../services/useOperacion.js'

export function FrentesPage() {
  const { usuario, api } = useAuth()
  const puedeEditar = usuario.rol === ADMIN
  const [activos, setActivos] = useState(false)
  const [frente, setFrente] = useState(null)
  const [nombre, setNombre] = useState('')
  const consulta = useConsulta(conFiltros('/frentes', { activos }))
  const operacion = useOperacion()

  function editar(item) {
    operacion.limpiarError()
    setFrente(item)
    setNombre(item?.nombre ?? '')
  }

  function guardar(evento) {
    evento.preventDefault()
    operacion.ejecutar(async () => {
      const ruta = frente ? `/frentes/${frente.id_frente}` : '/frentes'
      await api(ruta, { metodo: frente ? 'PUT' : 'POST', datos: { nombre } })
      editar(null)
      consulta.recargar()
    })
  }

  function cambiarEstado(item, eliminar) {
    const pregunta = eliminar ? '¿Eliminar este frente?' : '¿Desactivar este frente?'
    if (!window.confirm(pregunta)) return
    operacion.ejecutar(async () => {
      const ruta = `/frentes/${item.id_frente}`
      await api(eliminar ? ruta : `${ruta}/desactivar`, { metodo: eliminar ? 'DELETE' : 'PATCH' })
      if (frente?.id_frente === item.id_frente) editar(null)
      consulta.recargar()
    })
  }

  return (
    <>
      <h1>Frentes de obra</h1>
      <MensajeError>{operacion.error?.message}</MensajeError>
      <div className={puedeEditar ? 'columnas' : ''}>
        <section className="panel">
          <label className="casilla">
            <input type="checkbox" checked={activos} onChange={(e) => setActivos(e.target.checked)} />
            Solo activos
          </label>
          <EstadoConsulta consulta={consulta} vacio="No hay frentes de obra." />
          {consulta.datos?.length > 0 && (
            <div className="tabla-scroll">
              <table aria-label="Frentes de obra">
                <thead><tr><th>Nombre</th><th>Estado</th>{puedeEditar && <th>Acciones</th>}</tr></thead>
                <tbody>
                  {consulta.datos.map((item) => (
                    <tr key={item.id_frente}>
                      <td>{item.nombre}</td>
                      <td>{item.activo ? 'Activo' : 'Inactivo'}</td>
                      {puedeEditar && (
                        <td><div className="acciones">
                          <button type="button" className="boton-secundario" onClick={() => editar(item)} disabled={operacion.ocupado}>Editar</button>
                          {item.activo && <button type="button" className="boton-secundario" onClick={() => cambiarEstado(item, false)} disabled={operacion.ocupado}>Desactivar</button>}
                          <button type="button" className="boton-peligro" onClick={() => cambiarEstado(item, true)} disabled={operacion.ocupado}>Eliminar</button>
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
            <h2>{frente ? 'Editar frente' : 'Nuevo frente'}</h2>
            <form className="formulario" onSubmit={guardar}>
              <label>Nombre <input value={nombre} onChange={(e) => setNombre(e.target.value)} maxLength={100} required disabled={operacion.ocupado} /></label>
              <div className="acciones">
                <button disabled={operacion.ocupado}>Guardar</button>
                {frente && <button type="button" className="boton-secundario" onClick={() => editar(null)} disabled={operacion.ocupado}>Cancelar</button>}
              </div>
            </form>
          </section>
        )}
      </div>
    </>
  )
}
