from decimal import Decimal

from ..models import Almacen, Material, Stock, UnidadMedida
from ..repositories import catalogo_repository as repo
from ..repositories.persistencia import agregar, asignar_id, escritura, obtener
from ..utils.api import ErrorApi
from .kardex_service import KardexService


def buscar_material(id_material, *, bloquear=False):
    material = obtener(Material, id_material, bloquear=bloquear)
    if material is None:
        raise ErrorApi("El producto no existe.", 404, "PRODUCTO_NO_ENCONTRADO")
    return material


class MaterialService:
    def __init__(self, umbral_similitud):
        self.umbral_similitud = umbral_similitud

    def listar(self, q, categoria):
        return repo.listar_materiales(q, categoria)

    def listar_unidades(self):
        return repo.listar_unidades()

    def listar_almacenes(self):
        return repo.listar_almacenes()

    def existe_similar(self, nombre, excepto=None):
        return repo.materiales_similares(nombre, self.umbral_similitud, excepto)

    def _conflicto_sku(self):
        return ErrorApi("Ya existe un producto con ese SKU.", 409, "SKU_DUPLICADO")

    def _validar_datos(self, datos, material=None):
        id_actual = material.id_material if material is not None else None
        if repo.material_con_sku(datos["sku"], id_actual):
            raise self._conflicto_sku()

        if obtener(UnidadMedida, datos["id_unidad_base"]) is None:
            raise ErrorApi("La unidad base no existe.", 404, "UNIDAD_NO_ENCONTRADA")

    def _verificar_similares(self, nombre, confirmar, excepto=None):
        if confirmar:
            return
        similares = self.existe_similar(nombre, excepto)
        if similares:
            candidatos = [
                {"id_material": otro.id_material, "sku": otro.sku, "nombre": otro.nombre}
                for otro in similares
            ]
            raise ErrorApi(
                "Hay productos con un nombre similar. Confirma si el producto es distinto.",
                409,
                "POSIBLE_DUPLICADO",
                similares=candidatos,
            )

    def registrar(self, id_usuario, id_almacen, confirmar, **datos):
        with escritura({"material_sku_key": self._conflicto_sku()}):
            # El bloqueo impide que dos altas comprueben similitud al mismo tiempo.
            repo.bloquear_materiales()
            self._validar_datos(datos)
            if obtener(Almacen, id_almacen) is None:
                raise ErrorApi("El almacén no existe.", 404, "ALMACEN_NO_ENCONTRADO")
            self._verificar_similares(datos["nombre"], confirmar)

            material = Material(**datos, id_usuario_registro=id_usuario)
            agregar(material)
            asignar_id()
            agregar(Stock(id_material=material.id_material, id_almacen=id_almacen, cantidad=Decimal(0)))
        return material

    def editar(self, id_material, confirmar, **datos):
        with escritura({"material_sku_key": self._conflicto_sku()}):
            repo.bloquear_materiales()
            material = buscar_material(id_material, bloquear=True)
            self._validar_datos(datos, material)
            if datos["id_unidad_base"] != material.id_unidad_base and repo.unidad_base_en_uso(id_material):
                raise ErrorApi(
                    "El producto tiene conversiones, movimientos o stock en su unidad base.",
                    409,
                    "UNIDAD_BASE_EN_USO",
                )
            if datos["nombre"] != material.nombre:
                self._verificar_similares(datos["nombre"], confirmar, id_material)
            for campo, valor in datos.items():
                setattr(material, campo, valor)
        return material

    def consultar_kardex(self, id_material, almacen=None, desde=None, hasta=None):
        return KardexService().consultar(buscar_material(id_material), almacen, desde, hasta)
