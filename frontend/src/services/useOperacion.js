import { useState } from 'react'

export function useOperacion() {
  const [ocupado, setOcupado] = useState(false)
  const [error, setError] = useState(null)

  async function ejecutar(accion) {
    setOcupado(true)
    setError(null)
    try {
      await accion()
    } catch (fallo) {
      setError(fallo)
    } finally {
      setOcupado(false)
    }
  }

  return { ocupado, error, ejecutar, limpiarError: () => setError(null) }
}
