from datetime import datetime
from decimal import Decimal
from io import BytesIO

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font

from .kardex_service import LIMA


COLUMNAS = ("Fecha y hora", "Código", "Tipo", "Entrada", "Salida", "Saldo", "Unidad base",
            "Usuario", "Proveedor", "Factura", "Frente", "Solicitante")


def exportar_kardex(reporte):
    libro = Workbook(write_only=True)
    hoja = libro.create_sheet("Kardex")
    hoja.freeze_panes = "A6"
    for letra, ancho in zip("ABCDEFGHIJKL", (22, 15, 19, 13, 13, 13, 15, 23, 35, 19, 23, 24)):
        hoja.column_dimensions[letra].width = ancho

    def celda(valor, *, formato=None, cabecera=False):
        campo = WriteOnlyCell(hoja, value=valor)
        if isinstance(valor, str):
            campo.data_type = "s"  # Preserva los textos de usuario como texto literal.
        if formato:
            campo.number_format = formato
        if cabecera:
            campo.font = Font(bold=True)
        return campo

    hoja.append([celda("Producto"), celda(reporte["sku"]), celda(reporte["producto"])])
    hoja.append([celda("Almacén"), celda(reporte["almacen"] or "Todos")])
    hoja.append([celda("Desde"), celda(reporte["desde"]), celda("Hasta"), celda(reporte["hasta"])])
    hoja.append([celda("Unidad base"), celda(reporte["unidad_base"])])
    hoja.append([celda(titulo, cabecera=True) for titulo in COLUMNAS])
    for fila in reporte["filas"]:
        fecha = fila["fecha_hora"]
        if fecha:
            fecha = datetime.fromisoformat(fecha).astimezone(LIMA).replace(tzinfo=None)
        detalle = fila["detalle"] or {}
        hoja.append([
            celda(fecha, formato="dd/mm/yyyy hh:mm:ss"),
            celda(fila["codigo"]),
            celda("Saldo inicial" if fila["tipo"] == "SALDO_INICIAL" else fila["tipo"]),
            *[
                celda(Decimal(fila[clave]) if fila[clave] is not None else None, formato="0.00##")
                for clave in ("entrada", "salida", "saldo")
            ],
            celda(reporte["unidad_base"]), celda(fila["usuario"]),
            *[celda(detalle.get(clave)) for clave in ("proveedor", "factura", "frente", "solicitante")],
        ])
    archivo = BytesIO()
    libro.save(archivo)
    archivo.seek(0)
    return archivo
