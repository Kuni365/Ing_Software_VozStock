import { useState } from 'react'
import { Navigate } from 'react-router-dom'
import { MensajeError } from '../components/Mensajes.jsx'
import { useAuth } from '../context/AuthContext.jsx'

export function LoginPage() {
  const { iniciarSesion, usuario, cargando } = useAuth()
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)

  if (usuario) return <Navigate to="/productos" replace />
  if (cargando) return <main className="contenedor"><p role="status">Comprobando sesión…</p></main>

  async function enviar(evento) {
    evento.preventDefault()
    setEnviando(true)
    setError('')
    try {
      await iniciarSesion(Object.fromEntries(new FormData(evento.currentTarget)))
    } catch (fallo) {
      setError(fallo.message)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <main className="inicio">
      <section className="panel">
        <p className="marca">VozStock</p>
        <h1>Iniciar sesión</h1>
        <form className="formulario" onSubmit={enviar}>
          <label>Correo <input name="correo" type="email" autoComplete="username" maxLength={100} required /></label>
          <label>Contraseña <input name="contrasena" type="password" autoComplete="current-password" required /></label>
          <MensajeError>{error}</MensajeError>
          <button disabled={enviando}>{enviando ? 'Ingresando…' : 'Ingresar'}</button>
        </form>
      </section>
    </main>
  )
}
