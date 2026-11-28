from flask import Blueprint, current_app, request, send_file

from ..schemas.reporte import InventarioFiltroSchema, KardexFiltroSchema, ValorizacionFiltroSchema
from ..services.inventario_service import InventarioService
from ..services.kardex_excel import exportar_kardex
from ..services.material_service import MaterialService
from ..services.valorizacion_service import ValorizacionService
from ..utils.api import validar
from ..utils.seguridad import requiere_rol


reporte_controller = Blueprint("reportes", __name__, url_prefix="/api/reportes")
requiere_ingenieria = requiere_rol("INGENIERO_RESIDENTE", "ADMINISTRADOR")


@reporte_controller.get("/inventario")
@requiere_ingenieria
def inventario():
    filtros = validar(InventarioFiltroSchema(), request.args)
    return InventarioService().consultar(**filtros)


RUTA_KARDEX = "/kardex/<int(min=1, max=2147483647):id_material>"


def consultar_kardex(id_material):
    filtros = validar(KardexFiltroSchema(), request.args)
    servicio = MaterialService(current_app.config["MATERIAL_SIMILITUD_UMBRAL"])
    return servicio.consultar_kardex(id_material, **filtros)


@reporte_controller.get(RUTA_KARDEX)
@requiere_ingenieria
def kardex(id_material):
    return consultar_kardex(id_material)


@reporte_controller.get(RUTA_KARDEX + "/excel")
@requiere_ingenieria
def kardex_excel(id_material):
    return send_file(
        exportar_kardex(consultar_kardex(id_material)),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=f"kardex-{id_material}.xlsx",
    )


@reporte_controller.get("/valorizacion")
@requiere_rol("GERENCIA", "ADMINISTRADOR")
def valorizacion():
    filtros = validar(ValorizacionFiltroSchema(), request.args)
    return ValorizacionService().consultar(**filtros)
