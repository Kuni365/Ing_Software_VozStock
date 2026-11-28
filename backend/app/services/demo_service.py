from datetime import datetime, timedelta, timezone
from decimal import Decimal

from werkzeug.security import check_password_hash, generate_password_hash

from ..models import Usuario
from ..repositories import catalogo_repository as catalogo, demo_repository as demo
from ..repositories.persistencia import agregar, asignar_id, escritura
from ..repositories.usuario_repository import por_correo
from ..utils.api import ErrorApi
from .material_service import MaterialService
from .movimiento_service import MovimientoService


PREFIJO_SKU = "VZ-DEMO-"


CUENTAS = (
    ("Almacenero de demostración", "almacenero.demo@vozstock.test", "ALMACENERO"),
    ("Ingeniero de demostración", "ingeniero.demo@vozstock.test", "INGENIERO_RESIDENTE"),
    ("Gerencia de demostración", "gerencia.demo@vozstock.test", "GERENCIA"),
)

PRODUCTOS = (
    ("Cementos y agregados", "Cemento Portland tipo I", "bolsa"),
    ("Cementos y agregados", "Mortero premezclado", "bolsa"),
    ("Cementos y agregados", "Arena gruesa seca", "kg"),
    ("Cementos y agregados", "Piedra chancada 1/2", "kg"),
    ("Acero", "Barra corrugada 12 mm", "unidad"),
    ("Acero", "Malla electrosoldada", "unidad"),
    ("Acero", "Alambre recocido calibre 16", "kg"),
    ("Acero", "Clavo de acero 2 pulgadas", "kg"),
    ("Eléctricos", "Cable THW 12 AWG", "metro"),
    ("Eléctricos", "Tubo conduit 25 mm", "metro"),
    ("Eléctricos", "Caja octogonal galvanizada", "unidad"),
    ("Eléctricos", "Interruptor termomagnético", "unidad"),
    ("Acabados", "Cerámico antideslizante gris", "caja"),
    ("Acabados", "Pintura látex interior", "unidad"),
    ("Acabados", "Fragua impermeable", "bolsa"),
    ("Acabados", "Adhesivo porcelánico", "bolsa"),
    ("Sanitarios", "Tubo PVC presión 1/2", "metro"),
    ("Sanitarios", "Codo PVC 90 grados", "unidad"),
    ("Sanitarios", "Válvula esférica de bronce", "unidad"),
    ("Sanitarios", "Trampa para lavatorio", "unidad"),
)


class DemoService:
    def __init__(self, umbral):
        self.materiales = MaterialService(umbral)
        self.movimientos = MovimientoService()

    def _identidades(self, contrasena):
        identificadores = {}
        with escritura({}):
            for nombre, correo, rol in CUENTAS:
                usuario = por_correo(correo)
                if usuario is None:
                    usuario = Usuario(
                        nombre=nombre, correo=correo, rol=rol,
                        contrasena_hash=generate_password_hash(contrasena),
                    )
                    agregar(usuario)
                    asignar_id()
                elif usuario.rol != rol or not check_password_hash(usuario.contrasena_hash, contrasena):
                    raise ErrorApi(
                        f"La cuenta {correo} ya existe con otro rol o contraseña.",
                        409, "CUENTA_DEMO_EN_CONFLICTO",
                    )
                identificadores[rol] = usuario.id_usuario
        return identificadores

    def _productos(self, id_usuario, id_almacen):
        unidades = {unidad.nombre: unidad.id_unidad for unidad in catalogo.listar_unidades()}
        existentes = {material.sku: material for material in self.materiales.listar(PREFIJO_SKU, "")}
        materiales = []
        for indice, (categoria, nombre, unidad) in enumerate(PRODUCTOS):
            sku = f"{PREFIJO_SKU}{indice + 1:02d}"
            material = existentes.get(sku)
            if material is None:
                material = self.materiales.registrar(
                    id_usuario, id_almacen, True, sku=sku, nombre=nombre,
                    categoria=categoria, marca=None, id_unidad_base=unidades[unidad],
                    stock_minimo=Decimal(3 if indice % 4 == 0 else 6),
                )
            elif material.id_unidad_base != unidades[unidad]:
                raise ErrorApi(f"El producto {sku} tiene otra unidad base.", 409, "PRODUCTO_DEMO_EN_CONFLICTO")
            materiales.append((material.id_material, material.id_unidad_base))
        return materiales

    def sembrar(self, contrasena, total_movimientos):
        with demo.bloqueo_demo():
            id_usuario = self._identidades(contrasena)["ALMACENERO"]
            id_almacen = next(
                item.id_almacen for item in catalogo.listar_almacenes() if item.nombre == "Almacén principal"
            )
            productos = self._productos(id_usuario, id_almacen)
            proveedores = [item.id_proveedor for item in catalogo.listar_proveedores("")]
            frentes = [item.id_frente for item in catalogo.listar_frentes(True)]
            if not proveedores or not frentes:
                raise ErrorApi("Se requieren proveedores y frentes activos para la demo.", 409, "CATALOGO_DEMO_INCOMPLETO")
            existentes = demo.movimientos_demo(id_usuario)
            nuevos = self._registrar_movimientos(
                total_movimientos, existentes, id_usuario, id_almacen, productos, proveedores, frentes,
            )
        return len(productos), nuevos

    def _registrar_movimientos(self, total, existentes, usuario, almacen, productos, proveedores, frentes):
        fin = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        periodo = timedelta(weeks=8)
        inicio = fin - periodo
        nuevos = 0
        for indice in range(total):
            referencia = f"{demo.PREFIJO_DEMO}{indice + 1:06d}"
            if referencia in existentes:
                continue

            bloque, posicion = divmod(indice, len(productos))
            id_material, id_unidad = productos[posicion]
            recibido = 14 + posicion % 9
            fecha = inicio + periodo * indice / (total - 1)
            if bloque % 2 == 0:
                tipo, cantidad = "INGRESO", recibido
                datos = {
                    "id_proveedor": proveedores[(posicion + bloque // 2) % len(proveedores)],
                    "costo_unitario": Decimal("4.50") + Decimal(posicion) * Decimal("1.25") + bloque % 11,
                    "nro_factura": referencia, "confirmar": False,
                }
            else:
                tipo = "SALIDA"
                if posicion % 4 == 0:
                    cantidad = recibido - 2 if bloque == 1 else recibido
                else:
                    cantidad = recibido // 2
                datos = {
                    "id_frente": frentes[(posicion + bloque // 2) % len(frentes)],
                    "solicitante": "Cuadrilla de obra", "motivo": f"{referencia} · Consumo programado",
                }
            self.movimientos.registrar(
                tipo, usuario, id_material, almacen, id_unidad,
                Decimal(cantidad), fecha_hora=fecha, **datos,
            )
            nuevos += 1
        return nuevos
