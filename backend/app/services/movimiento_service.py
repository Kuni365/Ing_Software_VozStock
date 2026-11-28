from datetime import timezone
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

from ..models import Almacen, FrenteObra, Ingreso, Movimiento, Proveedor, Salida, UnidadMedida
from ..repositories import movimiento_repository as repo
from ..repositories.persistencia import agregar, asignar_id, escritura, obtener
from ..utils.api import ErrorApi
from .conversion_unidad_service import ConversionUnidadService
from .material_service import buscar_material


CENTESIMA = Decimal("0.01")
MAX_CANTIDAD_BASE = Decimal("99999999.99")
MAX_STOCK = Decimal("9999999999.99")


class MovimientoService:
    def __init__(self):
        self.conversiones = ConversionUnidadService()

    def _unidad_base(self, material):
        base = obtener(UnidadMedida, material.id_unidad_base) if material.id_unidad_base else None
        if base is None:
            raise ErrorApi("El producto no tiene unidad base.", 409, "PRODUCTO_SIN_UNIDAD_BASE")
        return base

    def _opciones(self, material, *, bloquear=False):
        base = self._unidad_base(material)
        opciones = {base.id_unidad: (base, Decimal(1))}
        for unidad, factor in repo.conversiones(material.id_material, bloquear=bloquear):
            opciones.setdefault(unidad.id_unidad, (unidad, factor))
        return base, opciones

    def _unidades_respuesta(self, base, opciones):
        return [
            {
                "id_unidad": unidad.id_unidad,
                "nombre": unidad.nombre,
                "factor": format(factor, "f"),
                "es_base": unidad.id_unidad == base.id_unidad,
            }
            for unidad, factor in opciones.values()
        ]

    def unidades(self, id_material):
        return self._unidades_respuesta(*self._opciones(buscar_material(id_material)))

    def _almacen(self, id_almacen):
        almacen = obtener(Almacen, id_almacen)
        if almacen is None:
            raise ErrorApi("El almacén no existe.", 404, "ALMACEN_NO_ENCONTRADO")
        return almacen

    def stock(self, id_material, almacen):
        material = buscar_material(id_material)
        self._almacen(almacen)
        base = self._unidad_base(material)
        registro = repo.stock(id_material, almacen)
        return {
            "cantidad": format(registro.cantidad if registro else Decimal("0.00"), "f"),
            "unidad_base": base.nombre,
        }

    def _convertir(self, material, id_unidad, cantidad):
        base, opciones = self._opciones(material, bloquear=True)
        if id_unidad not in opciones:
            raise ErrorApi(
                "La unidad no está habilitada para este producto.", 400, "UNIDAD_NO_PERMITIDA",
                unidades_permitidas=self._unidades_respuesta(base, opciones),
            )
        cantidad_base = self.conversiones.convertir(material.id_material, id_unidad, cantidad)
        if cantidad_base > MAX_CANTIDAD_BASE or cantidad_base != cantidad_base.quantize(CENTESIMA):
            raise ErrorApi(
                "La cantidad convertida debe caber exactamente en el saldo de dos decimales.",
                400,
                "PRECISION_STOCK_INVALIDA",
            )
        unidad, factor = opciones[id_unidad]
        return base, unidad, factor, cantidad_base.quantize(CENTESIMA)

    def _proveedor(self, id_proveedor, nro_factura, confirmar):
        # El bloqueo del proveedor hace atómica la consulta de duplicado y el alta.
        proveedor = obtener(Proveedor, id_proveedor, bloquear=True)
        if proveedor is None:
            raise ErrorApi("El proveedor no existe.", 404, "PROVEEDOR_NO_ENCONTRADO")
        if nro_factura and not confirmar and repo.factura_registrada(id_proveedor, nro_factura):
            raise ErrorApi(
                "La factura ya está registrada para este proveedor.", 409, "FACTURA_DUPLICADA",
                nro_factura=nro_factura,
            )
        return proveedor

    def _actualizar_ingreso(self, stock, ingreso):
        nueva_cantidad = stock.cantidad + ingreso.movimiento.cantidad_base
        if nueva_cantidad > MAX_STOCK:
            raise ErrorApi("El ingreso supera el saldo máximo permitido.", 400, "LIMITE_STOCK")

        valor_actual = stock.cantidad * (stock.costo_unitario or Decimal(0))
        # Cantidad en base por costo en base equivale al costo total de la compra.
        nuevo_costo = ((valor_actual + ingreso.calcular_costo_total()) / nueva_cantidad).quantize(
            CENTESIMA, rounding=ROUND_HALF_UP
        )
        if nuevo_costo > MAX_STOCK:
            raise ErrorApi(
                "El costo por unidad base supera el máximo permitido.", 400, "LIMITE_COSTO"
            )
        stock.costo_unitario = nuevo_costo
        stock.aumentar(ingreso.movimiento.cantidad_base.quantize(CENTESIMA))

    def _registrar_ingreso(self, movimiento, id_proveedor, costo_unitario, nro_factura, confirmar):
        nro_factura = nro_factura or None
        proveedor = self._proveedor(id_proveedor, nro_factura, confirmar)
        repo.asegurar_stock(movimiento.id_material, movimiento.id_almacen)
        stock = repo.stock(movimiento.id_material, movimiento.id_almacen, bloquear=True)
        ingreso = Ingreso(
            movimiento=movimiento, id_proveedor=id_proveedor,
            costo_unitario=costo_unitario, nro_factura=nro_factura,
        )
        self._actualizar_ingreso(stock, ingreso)
        return ingreso, stock, self._datos_ingreso(ingreso, proveedor)

    def _registrar_salida(self, movimiento, base, unidad, factor, id_frente, solicitante, motivo):
        frente = repo.frente_compartido(id_frente)
        if frente is None:
            raise ErrorApi("El frente de obra no existe.", 404, "FRENTE_NO_ENCONTRADO")
        if not frente.activo:
            raise ErrorApi("El frente de obra está inactivo.", 400, "FRENTE_INACTIVO")

        salida = Salida(
            movimiento=movimiento, id_frente=id_frente, solicitante=solicitante, motivo=motivo or None
        )
        stock = repo.stock(movimiento.id_material, movimiento.id_almacen, bloquear=True)
        disponible = stock.cantidad if stock else Decimal("0.00")
        if not salida.validar_stock(disponible):
            equivalente = (disponible / factor).quantize(CENTESIMA, rounding=ROUND_DOWN)
            raise ErrorApi(
                "La cantidad solicitada supera el stock disponible.", 409, "STOCK_INSUFICIENTE",
                stock_actual=format(disponible, "f"),
                unidad_base=base.nombre,
                stock_unidad_solicitada=format(equivalente, "f"),
                unidad_solicitada=unidad.nombre,
            )

        stock.disminuir(movimiento.cantidad_base.quantize(CENTESIMA))
        return salida, stock, self._datos_salida(salida, frente)

    def registrar(
        self, tipo, id_usuario, id_material, id_almacen, id_unidad, cantidad,
        *, fecha_hora=None, **datos,
    ):
        if cantidad <= 0:
            raise ErrorApi("La cantidad debe ser mayor que cero.", 400, "CANTIDAD_INVALIDA")

        with escritura({}):
            material = repo.material_compartido(id_material)
            if material is None:
                raise ErrorApi("El producto no existe.", 404, "PRODUCTO_NO_ENCONTRADO")
            almacen = self._almacen(id_almacen)
            base, unidad, factor, cantidad_base = self._convertir(material, id_unidad, cantidad)
            movimiento = Movimiento.registrar(
                tipo=tipo, id_usuario=id_usuario, id_material=id_material, id_almacen=id_almacen,
                cantidad=cantidad, cantidad_base=cantidad_base,
                unidad=self._guardar_unidad(unidad),
            )
            if fecha_hora is not None:
                movimiento.fecha_hora = fecha_hora.astimezone(timezone.utc).replace(tzinfo=None)
            if tipo == "INGRESO":
                detalle, stock, datos_detalle = self._registrar_ingreso(movimiento, **datos)
            else:
                detalle, stock, datos_detalle = self._registrar_salida(
                    movimiento, base, unidad, factor, **datos
                )
            # El ID se asigna con el stock bloqueado hasta que termina la transacción.
            agregar(detalle)
            asignar_id()
            respuesta = self._resumen(movimiento, material, almacen, base, stock.cantidad)
            respuesta.update(datos_detalle)
        return respuesta

    def _datos_ingreso(self, ingreso, proveedor):
        return {
            "id_proveedor": ingreso.id_proveedor,
            "proveedor": proveedor.razon_social,
            "nro_factura": ingreso.nro_factura,
            "costo_unitario": format(ingreso.costo_unitario, "f"),
            "costo_total": format(ingreso.calcular_costo_total().normalize(), "f"),
        }

    def _datos_salida(self, salida, frente):
        return {
            "id_frente": salida.id_frente,
            "frente": frente.nombre,
            "solicitante": salida.solicitante,
            "motivo": salida.motivo,
        }

    def _guardar_unidad(self, unidad):
        # La columna histórica solo admite 20 caracteres. Una referencia permite
        # registrar también unidades cuyos nombres son más largos.
        if len(unidad.nombre) <= 20 and not unidad.nombre.startswith("#"):
            return unidad.nombre
        return f"#{unidad.id_unidad}"

    def _nombre_unidad(self, nombre_guardado):
        if nombre_guardado.startswith("#") and nombre_guardado[1:].isdigit():
            unidad = obtener(UnidadMedida, int(nombre_guardado[1:]))
            if unidad is not None:
                return unidad.nombre
        return nombre_guardado

    def _resumen(self, movimiento, material, almacen, base, saldo):
        return {
            "id_movimiento": movimiento.id_movimiento,
            "codigo": movimiento.codigo,
            "tipo": movimiento.tipo,
            "fecha_hora": movimiento.fecha_hora.replace(tzinfo=timezone.utc).isoformat(),
            "id_usuario": movimiento.id_usuario,
            "id_material": movimiento.id_material,
            "id_almacen": movimiento.id_almacen,
            "producto": material.nombre,
            "almacen": almacen.nombre,
            "cantidad": format(movimiento.cantidad, "f"),
            "unidad": self._nombre_unidad(movimiento.unidad),
            "cantidad_base": format(movimiento.cantidad_base, "f"),
            "unidad_base": base.nombre,
            "stock_resultante": format(saldo.quantize(CENTESIMA), "f") if saldo is not None else None,
        }

    def detalle(self, id_movimiento):
        movimiento = obtener(Movimiento, id_movimiento)
        if movimiento is None:
            raise ErrorApi("El movimiento no existe.", 404, "MOVIMIENTO_NO_ENCONTRADO")
        material = buscar_material(movimiento.id_material)
        almacen = self._almacen(movimiento.id_almacen)
        base = self._unidad_base(material)
        respuesta = self._resumen(movimiento, material, almacen, base, repo.saldo_resultante(movimiento))
        if movimiento.tipo == "INGRESO":
            ingreso = obtener(Ingreso, id_movimiento)
            proveedor = obtener(Proveedor, ingreso.id_proveedor)
            respuesta.update(self._datos_ingreso(ingreso, proveedor))
        else:
            salida = obtener(Salida, id_movimiento)
            frente = obtener(FrenteObra, salida.id_frente)
            respuesta.update(self._datos_salida(salida, frente))
        return respuesta
