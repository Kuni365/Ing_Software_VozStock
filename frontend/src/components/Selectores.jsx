function Selector({ opciones, campoId, etiqueta, textoVacio, ...atributos }) {
  return (
    <select {...atributos}>
      <option value="">{textoVacio}</option>
      {opciones.map((opcion) => (
        <option key={opcion[campoId]} value={opcion[campoId]}>{etiqueta(opcion)}</option>
      ))}
    </select>
  )
}

export function SelectorUnidad(props) {
  return <Selector {...props} campoId="id_unidad" etiqueta={(item) => item.nombre} textoVacio="Selecciona una unidad" />
}

export function SelectorProveedor(props) {
  return <Selector {...props} campoId="id_proveedor" etiqueta={(item) => item.razon_social} textoVacio="Selecciona un proveedor" />
}

export function SelectorFrente(props) {
  return <Selector {...props} campoId="id_frente" etiqueta={(item) => item.nombre} textoVacio="Selecciona un frente" />
}

export function SelectorMaterial(props) {
  return <Selector {...props} campoId="id_material" etiqueta={(item) => `${item.nombre} · ${item.sku}`} textoVacio="Selecciona un producto" />
}
