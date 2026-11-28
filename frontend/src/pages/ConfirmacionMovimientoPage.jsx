import { Link, useLocation, useParams } from 'react-router-dom'
import { EstadoConsulta } from '../components/Mensajes.jsx'
import { useConsulta } from '../services/useConsulta.js'

export function ConfirmacionMovimientoPage() {
  const { id } = useParams()
  const { state } = useLocation()
  const respuesta = String(state?.id_movimiento) === id ? state : null
  const consulta = useConsulta(respuesta ? null : `/movimientos/${id}`)
  const movimiento = respuesta ?? consulta.datos
  if (!movimiento) return <EstadoConsulta consulta={consulta} />

  const ingreso = movimiento.tipo === 'INGRESO'
  const fecha = new Date(movimiento.fecha_hora).toLocaleString('es-PE')

  return (
    <>
      <h1>{ingreso ? 'Ingreso registrado' : 'Salida registrada'}</h1>
      <section className="panel panel-movimiento">
        <h2>{movimiento.codigo}</h2>
        <dl className="detalle-movimiento">
          <div><dt>Producto</dt><dd>{movimiento.producto}</dd></div>
          <div><dt>Almacén</dt><dd>{movimiento.almacen}</dd></div>
          <div><dt>Fecha y hora</dt><dd>{fecha}</dd></div>
          <div><dt>Cantidad registrada</dt><dd>{movimiento.cantidad} {movimiento.unidad}</dd></div>
          <div><dt>Cantidad en unidad base</dt><dd>{movimiento.cantidad_base} {movimiento.unidad_base}</dd></div>
          <div><dt>Stock resultante</dt><dd>{movimiento.stock_resultante} {movimiento.unidad_base}</dd></div>
          {ingreso ? (
            <>
              <div><dt>Proveedor</dt><dd>{movimiento.proveedor}</dd></div>
              {movimiento.nro_factura && <div><dt>Factura</dt><dd>{movimiento.nro_factura}</dd></div>}
              <div><dt>Costo unitario</dt><dd>{movimiento.costo_unitario}</dd></div>
              <div><dt>Costo total</dt><dd>{movimiento.costo_total}</dd></div>
            </>
          ) : (
            <>
              <div><dt>Frente de destino</dt><dd>{movimiento.frente}</dd></div>
              <div><dt>Solicitante</dt><dd>{movimiento.solicitante}</dd></div>
              {movimiento.motivo && <div><dt>Motivo</dt><dd>{movimiento.motivo}</dd></div>}
            </>
          )}
        </dl>
        <Link className="enlace-movimiento" to={ingreso ? '/ingresos/nuevo' : '/salidas/nueva'}>
          {ingreso ? 'Registrar otro ingreso' : 'Registrar otra salida'}
        </Link>
      </section>
    </>
  )
}
