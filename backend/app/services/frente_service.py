from ..models import FrenteObra
from ..repositories import catalogo_repository as repo
from ..repositories.persistencia import agregar, eliminar, escritura, obtener
from ..utils.api import ErrorApi


class FrenteService:
    def listar(self, activos):
        return repo.listar_frentes(activos)

    def _obtener(self, id_frente):
        frente = obtener(FrenteObra, id_frente)
        if frente is None:
            raise ErrorApi("El frente de obra no existe.", 404, "FRENTE_NO_ENCONTRADO")
        return frente

    def _validar_nombre(self, nombre, excepto=None):
        if repo.frente_con_nombre(nombre, excepto):
            raise ErrorApi("Ya existe un frente con ese nombre.", 409, "FRENTE_DUPLICADO")

    def registrar(self, nombre):
        with escritura({}):
            # Todas las escrituras toman el mismo bloqueo antes de consultar un frente.
            repo.bloquear_frentes()
            self._validar_nombre(nombre)
            frente = FrenteObra(nombre=nombre)
            agregar(frente)
        return frente

    def editar(self, id_frente, nombre):
        with escritura({}):
            repo.bloquear_frentes()
            frente = self._obtener(id_frente)
            self._validar_nombre(nombre, excepto=id_frente)
            frente.nombre = nombre
        return frente

    def desactivar(self, id_frente):
        with escritura({}):
            repo.bloquear_frentes()
            frente = self._obtener(id_frente)
            frente.activo = False
        return frente

    def eliminar(self, id_frente):
        conflictos = {
            "salida_id_frente_fkey": ErrorApi(
                "El frente tiene salidas asociadas. Puedes desactivarlo.", 409, "FRENTE_EN_USO"
            )
        }
        with escritura(conflictos):
            repo.bloquear_frentes()
            eliminar(self._obtener(id_frente))
