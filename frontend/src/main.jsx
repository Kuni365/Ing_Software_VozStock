import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'

import { Layout, RutaPrivada } from './components/Layout.jsx'
import { ADMIN, ALMACENERO, GERENCIA, INGENIERO, AuthProvider } from './context/AuthContext.jsx'
import { ConfirmacionMovimientoPage } from './pages/ConfirmacionMovimientoPage.jsx'
import { IngresoPage } from './pages/IngresoPage.jsx'
import { InventarioPage } from './pages/InventarioPage.jsx'
import { KardexPage } from './pages/KardexPage.jsx'
import { SalidaPage } from './pages/SalidaPage.jsx'
import { ConversionesPage } from './pages/ConversionesPage.jsx'
import { FrentesPage } from './pages/FrentesPage.jsx'
import { LoginPage } from './pages/LoginPage.jsx'
import { ProductosPage } from './pages/ProductosPage.jsx'
import { ProveedoresPage } from './pages/ProveedoresPage.jsx'
import { ValorizacionPage } from './pages/ValorizacionPage.jsx'
import './styles/app.css'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route element={<RutaPrivada />}>
            <Route element={<Layout />}>
              <Route path="/productos" element={<ProductosPage />} />
              <Route path="/proveedores" element={<ProveedoresPage />} />
              <Route path="/frentes" element={<FrentesPage />} />
              <Route element={<RutaPrivada roles={[ADMIN, ALMACENERO]} />}>
                <Route path="/ingresos/nuevo" element={<IngresoPage />} />
                <Route path="/salidas/nueva" element={<SalidaPage />} />
                <Route path="/movimientos/:id" element={<ConfirmacionMovimientoPage />} />
              </Route>
              <Route element={<RutaPrivada roles={[ADMIN, INGENIERO]} />}>
                <Route path="/inventario" element={<InventarioPage />} />
                <Route path="/kardex" element={<KardexPage />} />
              </Route>
              <Route element={<RutaPrivada roles={[ADMIN, GERENCIA]} />}>
                <Route path="/valorizacion" element={<ValorizacionPage />} />
              </Route>
              <Route element={<RutaPrivada roles={[ADMIN]} />}>
                <Route path="/conversiones" element={<ConversionesPage />} />
              </Route>
            </Route>
          </Route>
          <Route path="*" element={<Navigate to="/productos" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>,
)
