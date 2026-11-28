import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { solicitar } from '../services/api.js'

const AuthContext = createContext(null)
const CLAVE_SESION = 'vozstock.sesion'

export const ADMIN = 'ADMINISTRADOR'
export const ALMACENERO = 'ALMACENERO'
export const INGENIERO = 'INGENIERO_RESIDENTE'
export const GERENCIA = 'GERENCIA'

export function AuthProvider({ children }) {
  const [sesion, setSesion] = useState(() => {
    const token = sessionStorage.getItem(CLAVE_SESION)
    return token ? { token, usuario: null } : null
  })
  const token = sesion?.token
  const usuario = sesion?.usuario

  const cerrarSesion = useCallback(() => {
    sessionStorage.removeItem(CLAVE_SESION)
    setSesion(null)
  }, [])

  const api = useCallback(async (ruta, opciones) => {
    try {
      return await solicitar(ruta, { ...opciones, token })
    } catch (error) {
      if (error.estado === 401 && sessionStorage.getItem(CLAVE_SESION) === token) {
        cerrarSesion()
      }
      throw error
    }
  }, [cerrarSesion, token])

  useEffect(() => {
    if (!token || usuario) return
    const peticion = new AbortController()
    api('/auth/me', { signal: peticion.signal })
      .then((actual) => {
        if (!peticion.signal.aborted && sessionStorage.getItem(CLAVE_SESION) === token) {
          setSesion({ token, usuario: actual })
        }
      })
      .catch(() => {
        if (!peticion.signal.aborted && sessionStorage.getItem(CLAVE_SESION) === token) {
          cerrarSesion()
        }
      })
    return () => peticion.abort()
  }, [api, cerrarSesion, token, usuario])

  async function iniciarSesion(datos) {
    const respuesta = await solicitar('/auth/login', { metodo: 'POST', datos })
    sessionStorage.setItem(CLAVE_SESION, respuesta.access_token)
    setSesion({ token: respuesta.access_token, usuario: respuesta.usuario })
  }

  return (
    <AuthContext.Provider value={{
      usuario,
      cargando: Boolean(token && !usuario),
      api,
      iniciarSesion,
      cerrarSesion,
    }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
