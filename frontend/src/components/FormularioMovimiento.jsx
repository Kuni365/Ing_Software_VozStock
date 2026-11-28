import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import { conFiltros } from '../services/api.js'
import { useConsulta } from '../services/useConsulta.js'
import { useOperacion } from '../services/useOperacion.js'
import { EstadoConsulta, MensajeError } from './Mensajes.jsx'
import { SelectorFrente, SelectorMaterial, SelectorProveedor, SelectorUnidad } from './Selectores.jsx'

function costoTotalVivo(cantidad, costo) {
  if (!cantidad || costo == null || costo === '') return null
  const centesimas = [cantidad, costo].map((valor) => Number(valor) * 100)
  if (centesimas.some((valor) => !Number.isFinite(valor) || valor < 0 || valor > 999999999999)) {
    return null
  }
  const [unidades, centavos] = centesimas.map((valor) => BigInt(Math.round(valor)))
  const total = String(unidades * centavos).padStart(5, '0')
  return `${total.slice(0, -4)}.${total.slice(-4)}`.replace(/\.?0+$/, '')
}

export function FormularioMovimiento({ tipo = 'INGRESO' }) {
  const esIngreso = tipo === 'INGRESO'
  const { api } = useAuth()
  const navegar = useNavigate()
  const [datos, setDatos] = useState({})
  const consultaProductos = useConsulta('/materiales')
  const consultaAlmacenes = useConsulta('/almacenes')
  const consultaProveedores = useConsulta(esIngreso ? '/proveedores' : null)
  const consultaFrentes = useConsulta(esIngreso ? null : conFiltros('/frentes', { activos: true }))
  const almacenes = consultaAlmacenes.datos ?? []
  const idAlmacen = datos.id_almacen || (almacenes.length === 1 ? almacenes[0].id_almacen : '')
  const rutaMaterial = datos.id_material ? `/materiales/${datos.id_material}` : null
  const consultaUnidades = useConsulta(rutaMaterial && `${rutaMaterial}/unidades`)
  const consultaStock = useConsulta(!esIngreso && rutaMaterial && idAlmacen
    ? conFiltros(`${rutaMaterial}/stock`, { almacen: idAlmacen })
    : null)
  const unidades = consultaUnidades.datos ?? []
  const base = unidades.find((item) => item.es_base)
  const idUnidad = datos.id_unidad || base?.id_unidad || ''
  const consultaConversion = useConsulta(rutaMaterial && idUnidad && Number(datos.cantidad) > 0
    ? conFiltros(`${rutaMaterial}/convertir`, { unidad: idUnidad, cantidad: datos.cantidad })
    : null)
  const operacion = useOperacion()
  const costoTotal = costoTotalVivo(datos.cantidad, datos.costo_unitario)
  const facturaDuplicada = operacion.error?.codigo === 'FACTURA_DUPLICADA'
  const stockInsuficiente = operacion.error?.codigo === 'STOCK_INSUFICIENTE'
    ? operacion.error.respuesta
    : null

  function cambiar(evento) {
    const { name, value } = evento.target
    operacion.limpiarError()
    setDatos((anterior) => ({
      ...anterior,
      [name]: value,
      ...(name === 'id_material' ? { id_unidad: '' } : {}),
    }))
  }

  function guardar(confirmar = false) {
    const detalle = esIngreso ? {
      id_proveedor: Number(datos.id_proveedor),
      costo_unitario: datos.costo_unitario,
      nro_factura: datos.nro_factura || null,
      confirmar,
    } : {
      id_frente: Number(datos.id_frente),
      solicitante: datos.solicitante,
      motivo: datos.motivo || null,
    }

    operacion.ejecutar(async () => {
      try {
        const respuesta = await api(esIngreso ? '/ingresos' : '/salidas', {
          metodo: 'POST',
          datos: {
            id_material: Number(datos.id_material),
            id_almacen: Number(idAlmacen),
            id_unidad: Number(idUnidad),
            cantidad: datos.cantidad,
            ...detalle,
          },
        })
        navegar(`/movimientos/${respuesta.id_movimiento}`, { state: respuesta })
      } catch (error) {
        if (error.codigo === 'STOCK_INSUFICIENTE') consultaStock.recargar()
        if (error.codigo === 'UNIDAD_NO_PERMITIDA') {
          setDatos((anterior) => ({ ...anterior, id_unidad: '' }))
          consultaUnidades.recargar()
        }
        throw error
      }
    })
  }

  return (
    <section className="panel panel-movimiento">
      <form className="formulario formulario-movimiento" onSubmit={(evento) => {
        evento.preventDefault()
        guardar()
      }}>
        <fieldset disabled={operacion.ocupado}>
          <label>Producto
            <SelectorMaterial name="id_material" opciones={consultaProductos.datos ?? []}
              value={datos.id_material ?? ''} onChange={cambiar} required />
          </label>
          <label>Almacén
            <select name="id_almacen" value={idAlmacen} onChange={cambiar} required>
              <option value="">Selecciona un almacén</option>
              {almacenes.map((item) => <option key={item.id_almacen} value={item.id_almacen}>{item.nombre}</option>)}
            </select>
          </label>
          <EstadoConsulta consulta={consultaStock} />
          {consultaStock.datos && (
            <output aria-live="polite" className="resumen-movimiento">
              Stock disponible <strong>{consultaStock.datos.cantidad} {consultaStock.datos.unidad_base}</strong>
            </output>
          )}
          <div className="filtros">
            <label>Cantidad
              <input name="cantidad" type="number" min="0.01" step="0.01" inputMode="decimal"
                value={datos.cantidad ?? ''} onChange={cambiar} required />
            </label>
            <label>Unidad
              <SelectorUnidad name="id_unidad" opciones={unidades} value={idUnidad}
                onChange={cambiar} required />
            </label>
          </div>
          <EstadoConsulta consulta={consultaUnidades} />
          <MensajeError>{consultaProductos.error || consultaAlmacenes.error}</MensajeError>
          {consultaConversion.datos && (
            <output aria-live="polite" className="resumen-movimiento">
              Equivalente en unidad base <strong>{consultaConversion.datos.cantidad_base} {base?.nombre}</strong>
            </output>
          )}
          {esIngreso ? (
            <>
              <label>Proveedor
                <SelectorProveedor name="id_proveedor" opciones={consultaProveedores.datos ?? []}
                  value={datos.id_proveedor ?? ''} onChange={cambiar} required />
              </label>
              <label>Costo unitario
                <input name="costo_unitario" type="number" min="0" step="0.01" inputMode="decimal"
                  value={datos.costo_unitario ?? ''} onChange={cambiar} required />
              </label>
              <label>Número de factura
                <input name="nro_factura" maxLength={20} value={datos.nro_factura ?? ''} onChange={cambiar} />
              </label>
              {costoTotal != null && (
                <output aria-live="polite" className="resumen-movimiento">
                  Costo total <strong>{costoTotal}</strong>
                </output>
              )}
              <EstadoConsulta consulta={consultaProveedores} vacio="No hay proveedores disponibles." />
            </>
          ) : (
            <>
              <label>Frente de destino
                <SelectorFrente name="id_frente" opciones={consultaFrentes.datos ?? []}
                  value={datos.id_frente ?? ''} onChange={cambiar} required />
              </label>
              <EstadoConsulta consulta={consultaFrentes} vacio="No hay frentes activos." />
              <label>Solicitante
                <input name="solicitante" maxLength={100} value={datos.solicitante ?? ''}
                  onChange={cambiar} required />
              </label>
              <label>Motivo
                <input name="motivo" maxLength={150} value={datos.motivo ?? ''} onChange={cambiar} />
              </label>
            </>
          )}
          {facturaDuplicada ? (
            <div className="mensaje mensaje-aviso" role="alert">
              <strong>Factura repetida</strong>
              <p>{operacion.error.message}</p>
              <button type="button" onClick={() => guardar(true)}>Confirmar y registrar</button>
            </div>
          ) : stockInsuficiente ? (
            <div className="mensaje mensaje-error" role="alert">
              <strong>{stockInsuficiente.error}</strong>
              <p>Stock actual <strong>{stockInsuficiente.stock_actual} {stockInsuficiente.unidad_base}</strong></p>
              {stockInsuficiente.unidad_solicitada !== stockInsuficiente.unidad_base && (
                <p>Disponible en la unidad solicitada <strong>{stockInsuficiente.stock_unidad_solicitada} {stockInsuficiente.unidad_solicitada}</strong></p>
              )}
            </div>
          ) : <MensajeError>{operacion.error?.message || consultaConversion.error}</MensajeError>}
          <button>{operacion.ocupado ? 'Guardando…' : esIngreso ? 'Registrar ingreso' : 'Registrar salida'}</button>
        </fieldset>
      </form>
    </section>
  )
}
