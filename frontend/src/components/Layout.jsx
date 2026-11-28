import { Navigate, NavLink, Outlet } from 'react-router-dom'
import { ADMIN, ALMACENERO, GERENCIA, INGENIERO, useAuth } from '../context/AuthContext.jsx'

const ROLES = {
  ADMINISTRADOR: 'Administrador',
  ALMACENERO: 'Almacenero',
  INGENIERO_RESIDENTE: 'Ingeniero residente',
  GERENCIA: 'Gerencia',
}

export function RutaPrivada({ roles }) {
  const { usuario, cargando } = useAuth()
  if (cargando) return <main className="contenedor"><p role="status">Comprobando sesión…</p></main>
  if (!usuario) return <Navigate to="/login" replace />
  if (roles && !roles.includes(usuario.rol)) return <Navigate to="/productos" replace />
  return <Outlet />
}

export function Layout() {
  const { usuario, cerrarSesion } = useAuth()
  const operaInventario = [ADMIN, ALMACENERO].includes(usuario.rol)

  return (
    <>
      <header className="encabezado">
        <div className="contenedor barra">
          <NavLink className="marca" to="/productos">VozStock</NavLink>
          <nav aria-label="Menú principal">
            {operaInventario && (
              <>
                <NavLink to="/ingresos/nuevo">Ingresos</NavLink>
                <NavLink to="/salidas/nueva">Salidas</NavLink>
              </>
            )}
            {[ADMIN, INGENIERO].includes(usuario.rol) && (
              <>
                <NavLink to="/inventario">Inventario</NavLink>
                <NavLink to="/kardex">Kardex</NavLink>
              </>
            )}
            {[ADMIN, GERENCIA].includes(usuario.rol) && <NavLink to="/valorizacion">Dashboard</NavLink>}
            <NavLink to="/productos">Productos</NavLink>
            <NavLink to="/proveedores">Proveedores</NavLink>
            <NavLink to="/frentes">Frentes de obra</NavLink>
            {usuario.rol === ADMIN && <NavLink to="/conversiones">Conversiones</NavLink>}
          </nav>
          <div className="sesion">
            <span title={usuario.nombre}>{ROLES[usuario.rol]}</span>
            <button type="button" className="boton-secundario" onClick={cerrarSesion}>Salir</button>
          </div>
        </div>
      </header>
      <main className="contenedor contenido">
        <Outlet />
      </main>
    </>
  )
}
