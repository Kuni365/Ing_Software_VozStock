import { FormularioMovimiento } from '../components/FormularioMovimiento.jsx'

export function SalidaPage() {
  return (
    <>
      <h1>Registrar salida</h1>
      <FormularioMovimiento tipo="SALIDA" />
    </>
  )
}
