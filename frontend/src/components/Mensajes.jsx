export function MensajeError({ children }) {
  return children ? <p className="mensaje mensaje-error" role="alert">{children}</p> : null
}

export function EstadoConsulta({ consulta, vacio }) {
  if (consulta.error) return <MensajeError>{consulta.error}</MensajeError>
  if (consulta.cargando) return <p role="status">Cargando…</p>
  if (consulta.datos?.length === 0 && vacio) return <p className="secundario">{vacio}</p>
  return null
}
