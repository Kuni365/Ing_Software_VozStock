import { useState } from 'react'
import { EstadoConsulta, MensajeError } from '../components/Mensajes.jsx'
import { SelectorMaterial, SelectorUnidad } from '../components/Selectores.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { conFiltros } from '../services/api.js'
import { useConsulta } from '../services/useConsulta.js'
import { useOperacion } from '../services/useOperacion.js'

const FORMATO = new Intl.NumberFormat('es-PE', { maximumFractionDigits: 6 })

function ConfiguracionConversiones({ material, unidades }) {
  const { api } = useAuth()
  const [origen, setOrigen] = useState('')
  const [factor, setFactor] = useState('')
  const [unidadPrueba, setUnidadPrueba] = useState('')
  const [cantidad, setCantidad] = useState('1')
  const ruta = `/materiales/${material.id_material}`
  const consulta = useConsulta(`${ruta}/conversiones`)
  const conversiones = consulta.datos ?? []
  const operacion = useOperacion()
  const base = unidades.find((unidad) => unidad.id_unidad === material.id_unidad_base)
  const unidadesOrigen = unidades.filter((unidad) => unidad.id_unidad !== material.id_unidad_base)
  const idsGuardados = conversiones.map((item) => String(item.id_unidad_origen))
  const opcionesPrueba = unidades.filter((unidad) => {
    const id = String(unidad.id_unidad)
    return idsGuardados.includes(id) || id === origen
  })
  const unidadActiva = opcionesPrueba.some((unidad) => String(unidad.id_unidad) === unidadPrueba)
    ? unidadPrueba
    : origen || idsGuardados[0] || ''
  const guardada = idsGuardados.includes(unidadActiva)
  const cantidadValida = cantidad !== '' && Number(cantidad) >= 0
  const vistaGuardada = useConsulta(guardada && cantidadValida
    ? conFiltros(`${ruta}/convertir`, { unidad: unidadActiva, cantidad })
    : null)
  const estimada = !guardada && unidadActiva && Number(factor) > 0 && cantidadValida
    ? FORMATO.format(Number(cantidad) * Number(factor))
    : null
  const equivalencia = vistaGuardada.datos?.cantidad_base ?? estimada

  function guardar(evento) {
    evento.preventDefault()
    operacion.ejecutar(async () => {
      await api(`${ruta}/conversiones`, {
        metodo: 'POST',
        datos: { id_unidad_origen: Number(origen), factor },
      })
      setUnidadPrueba(origen)
      setOrigen('')
      setFactor('')
      consulta.recargar()
    })
  }

  function eliminar(conversion) {
    if (!window.confirm('¿Eliminar esta conversión?')) return
    operacion.ejecutar(async () => {
      await api(`${ruta}/conversiones/${conversion.id_conversion}`, { metodo: 'DELETE' })
      if (String(conversion.id_unidad_origen) === unidadPrueba) setUnidadPrueba('')
      consulta.recargar()
    })
  }

  return (
    <>
      <MensajeError>{operacion.error?.message}</MensajeError>
      <div className="columnas">
        <section className="panel">
          <h2>Conversiones registradas</h2>
          <EstadoConsulta consulta={consulta} vacio="Este producto aún no tiene conversiones." />
          {conversiones.length > 0 && (
            <div className="tabla-scroll">
              <table aria-label="Conversiones registradas">
                <thead><tr><th>Unidad mayor</th><th>Unidades base</th><th>Acciones</th></tr></thead>
                <tbody>
                  {conversiones.map((item) => {
                    const unidad = unidades.find((opcion) => opcion.id_unidad === item.id_unidad_origen)
                    return (
                      <tr key={item.id_conversion}>
                        <td>{unidad?.nombre ?? '—'}</td>
                        <td>{FORMATO.format(Number(item.factor))} {base?.nombre}</td>
                        <td><button type="button" className="boton-peligro" onClick={() => eliminar(item)} disabled={operacion.ocupado}>Eliminar</button></td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
          {opcionesPrueba.length > 0 && (
            <div className="vista-previa">
              <h2>Vista previa</h2>
              <div className="filtros">
                <label>Cantidad en unidad mayor
                  <input type="number" min="0" step="0.01" value={cantidad} onChange={(e) => setCantidad(e.target.value)} />
                </label>
                <div className="campo">
                  <label htmlFor="unidad-prueba">Unidad a convertir</label>
                  <SelectorUnidad id="unidad-prueba" opciones={opcionesPrueba} value={unidadActiva} onChange={(e) => setUnidadPrueba(e.target.value)} />
                </div>
              </div>
              <EstadoConsulta consulta={vistaGuardada} />
              <output aria-live="polite">
                {equivalencia != null && `${equivalencia} ${base?.nombre ?? ''}`}
              </output>
            </div>
          )}
        </section>
        <section className="panel">
          <h2>Nueva conversión</h2>
          <form className="formulario" onSubmit={guardar}>
            <fieldset disabled={operacion.ocupado || !base}>
              <label>Unidad base <input value={base?.nombre ?? ''} readOnly /></label>
              <div className="campo">
                <label htmlFor="unidad-origen">Unidad mayor</label>
                <SelectorUnidad id="unidad-origen" opciones={unidadesOrigen} value={origen} required onChange={(e) => {
                  setOrigen(e.target.value)
                  setUnidadPrueba(e.target.value)
                }} />
              </div>
              <label>Factor
                <input type="number" min="0.0001" max="99999999.9999" step="0.0001" value={factor} onChange={(e) => setFactor(e.target.value)} required />
              </label>
              <button>Guardar conversión</button>
            </fieldset>
            {!base && <MensajeError>El producto debe tener una unidad base.</MensajeError>}
          </form>
        </section>
      </div>
    </>
  )
}

export function ConversionesPage() {
  const [idMaterial, setIdMaterial] = useState('')
  const productos = useConsulta('/materiales')
  const unidades = useConsulta('/unidades')
  const material = productos.datos?.find((item) => String(item.id_material) === idMaterial)

  return (
    <>
      <h1>Conversiones</h1>
      <section className="panel seleccion">
        <div className="campo">
          <label htmlFor="producto-conversion">Producto</label>
          <SelectorMaterial id="producto-conversion" opciones={productos.datos ?? []} value={idMaterial} onChange={(e) => setIdMaterial(e.target.value)} />
        </div>
        <EstadoConsulta consulta={productos} vacio="No hay productos disponibles." />
        <EstadoConsulta consulta={unidades} vacio="No hay unidades disponibles." />
      </section>
      {material && unidades.datos && (
        <ConfiguracionConversiones key={idMaterial} material={material} unidades={unidades.datos} />
      )}
    </>
  )
}
