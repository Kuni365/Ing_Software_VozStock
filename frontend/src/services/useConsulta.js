import { useEffect, useState } from 'react'
import { useAuth } from '../context/AuthContext.jsx'

export function useConsulta(ruta) {
  const { api } = useAuth()
  const [version, setVersion] = useState(0)
  const [resultado, setResultado] = useState(null)

  useEffect(() => {
    if (!ruta) return
    const peticion = new AbortController()

    api(ruta, { signal: peticion.signal })
      .then((datos) => {
        if (!peticion.signal.aborted) setResultado({ ruta, version, datos })
      })
      .catch((error) => {
        if (!peticion.signal.aborted) setResultado({ ruta, version, error: error.message })
      })

    return () => peticion.abort()
  }, [api, ruta, version])

  const actual = resultado?.ruta === ruta && resultado?.version === version
  return {
    datos: actual ? resultado.datos : undefined,
    error: actual ? resultado.error : undefined,
    cargando: Boolean(ruta && !actual),
    recargar: () => setVersion((anterior) => anterior + 1),
  }
}
