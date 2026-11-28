from ..models import ConversionUnidad, UnidadMedida
from ..repositories import catalogo_repository as repo
from ..repositories.persistencia import agregar, eliminar, escritura, obtener
from ..utils.api import ErrorApi
from .material_service import buscar_material


class ConversionUnidadService:
    def listar(self, id_material):
        buscar_material(id_material)
        return repo.listar_conversiones(id_material)

    def registrar(self, id_material, id_unidad_origen, factor):
        conflictos = {
            "uq_conversion_unidad_material_origen": ErrorApi(
                "Ya existe una conversión para esta unidad y producto.",
                409,
                "CONVERSION_DUPLICADA",
            )
        }
        with escritura(conflictos):
            material = buscar_material(id_material, bloquear=True)
            if material.id_unidad_base is None:
                raise ErrorApi("El producto no tiene unidad base.", 409, "PRODUCTO_SIN_UNIDAD_BASE")
            if id_unidad_origen == material.id_unidad_base:
                raise ErrorApi("Elige una unidad distinta de la base.", 400, "UNIDAD_ORIGEN_IGUAL_A_BASE")
            if obtener(UnidadMedida, id_unidad_origen) is None:
                raise ErrorApi("La unidad de origen no existe.", 404, "UNIDAD_NO_ENCONTRADA")
            if factor <= 0:
                raise ErrorApi("El factor debe ser mayor que cero.", 400, "FACTOR_INVALIDO")

            conversion = ConversionUnidad(
                id_material=id_material, id_unidad_origen=id_unidad_origen, factor=factor
            )
            agregar(conversion)
        return conversion

    def eliminar(self, id_material, id_conversion):
        with escritura({}):
            conversion = obtener(ConversionUnidad, id_conversion, bloquear=True)
            if conversion is None or conversion.id_material != id_material:
                raise ErrorApi("La conversión no existe.", 404, "CONVERSION_NO_ENCONTRADA")
            eliminar(conversion)

    def convertir(self, material, unidad, cantidad):
        producto = buscar_material(material)
        if producto.id_unidad_base is None:
            raise ErrorApi("El producto no tiene unidad base.", 409, "PRODUCTO_SIN_UNIDAD_BASE")
        if unidad == producto.id_unidad_base:
            return cantidad
        conversion = repo.conversion_por_unidad(producto.id_material, unidad)
        if conversion is None:
            raise ErrorApi(
                "El producto no tiene una conversión para esa unidad.", 400, "CONVERSION_NO_CONFIGURADA"
            )
        return conversion.convertir(cantidad)
