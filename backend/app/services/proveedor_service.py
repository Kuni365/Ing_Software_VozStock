import re

from ..models import Proveedor
from ..repositories import catalogo_repository as repo
from ..repositories.persistencia import agregar, eliminar, escritura, obtener
from ..utils.api import ErrorApi


PREFIJOS_RUC = ("10", "15", "16", "17", "20")
PESOS_RUC = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)


def validar_ruc(ruc):
    if not re.fullmatch(r"[0-9]{11}", ruc):
        raise ErrorApi("El RUC debe tener 11 dígitos numéricos.", 400, "RUC_INVALIDO")
    if not ruc.startswith(PREFIJOS_RUC):
        raise ErrorApi("El RUC debe empezar con 10, 15, 16, 17 o 20.", 400, "RUC_INVALIDO")

    suma = sum(int(digito) * peso for digito, peso in zip(ruc[:10], PESOS_RUC))
    verificador = (11 - suma % 11) % 10
    if int(ruc[-1]) != verificador:
        raise ErrorApi("El dígito verificador del RUC no es válido.", 400, "RUC_INVALIDO")


class ProveedorService:
    def listar(self, q):
        return repo.listar_proveedores(q)

    def _obtener(self, id_proveedor):
        proveedor = obtener(Proveedor, id_proveedor, bloquear=True)
        if proveedor is None:
            raise ErrorApi("El proveedor no existe.", 404, "PROVEEDOR_NO_ENCONTRADO")
        return proveedor

    def _conflicto_ruc(self):
        return {"proveedor_ruc_key": ErrorApi("El RUC ya está registrado.", 409, "RUC_DUPLICADO")}

    def registrar(self, ruc, razon_social):
        validar_ruc(ruc)
        with escritura(self._conflicto_ruc()):
            proveedor = Proveedor(ruc=ruc, razon_social=razon_social)
            agregar(proveedor)
        return proveedor

    def editar(self, id_proveedor, ruc, razon_social):
        validar_ruc(ruc)
        with escritura(self._conflicto_ruc()):
            proveedor = self._obtener(id_proveedor)
            proveedor.ruc = ruc
            proveedor.razon_social = razon_social
        return proveedor

    def eliminar(self, id_proveedor):
        conflictos = {
            "ingreso_id_proveedor_fkey": ErrorApi(
                "El proveedor tiene ingresos asociados.", 409, "PROVEEDOR_EN_USO"
            )
        }
        with escritura(conflictos):
            eliminar(self._obtener(id_proveedor))
