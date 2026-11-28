export class ErrorApi extends Error {
  constructor(estado, respuesta) {
    super(respuesta?.error || 'No se pudo completar la solicitud.')
    this.estado = estado
    this.codigo = respuesta?.codigo
    this.respuesta = respuesta
  }
}

export function conFiltros(ruta, filtros) {
  const parametros = new URLSearchParams()
  for (const [nombre, valor] of Object.entries(filtros)) {
    if (valor !== '' && valor != null) parametros.set(nombre, valor)
  }
  const consulta = parametros.toString()
  return consulta ? `${ruta}?${consulta}` : ruta
}

export async function solicitar(ruta, { token, metodo = 'GET', datos, signal, archivo = false } = {}) {
  const headers = { Accept: archivo ? 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' : 'application/json' }
  if (token) headers.Authorization = `Bearer ${token}`
  if (datos !== undefined) headers['Content-Type'] = 'application/json'

  let respuesta
  try {
    respuesta = await fetch(`/api${ruta}`, {
      method: metodo,
      headers,
      body: datos === undefined ? undefined : JSON.stringify(datos),
      signal,
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new Error('No se pudo conectar con VozStock.')
  }

  if (respuesta.status === 204) return null
  if (archivo && respuesta.ok) return respuesta.blob()
  const contenido = respuesta.headers.get('content-type') || ''
  const cuerpo = contenido.includes('application/json') ? await respuesta.json() : null
  if (!respuesta.ok) throw new ErrorApi(respuesta.status, cuerpo)
  return cuerpo
}
