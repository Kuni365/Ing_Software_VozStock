from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from ..models import Almacen, UnidadMedida
from ..repositories import reporte_repository
from ..repositories.persistencia import obtener
from ..utils.api import ErrorApi


LIMA = ZoneInfo("America/Lima")


def inicio_utc(dia):
    # PostgreSQL guarda los timestamps del movimiento sin zona, en UTC.
    return datetime.combine(dia, time.min, LIMA).astimezone(timezone.utc).replace(tzinfo=None)


class KardexService:
    def consultar(self, material, almacen, desde, hasta):
        if desde and hasta and desde > hasta:
            raise ErrorApi("La fecha inicial debe ser anterior o igual a la final.", 400, "RANGO_FECHAS_INVALIDO")
        destino = obtener(Almacen, almacen) if almacen is not None else None
        if almacen is not None and destino is None:
            raise ErrorApi("El almacén no existe.", 404, "ALMACEN_NO_ENCONTRADO")
        unidad = obtener(UnidadMedida, material.id_unidad_base) if material.id_unidad_base else None
        inicio = inicio_utc(desde) if desde else None
        limite = inicio_utc(hasta + timedelta(days=1)) if hasta and hasta < date.max else None
        resultado = reporte_repository.movimientos_kardex(material.id_material, almacen, inicio, limite)

        filas = []
        saldo = Decimal(0)
        for indice, fila in enumerate(resultado):
            movimiento = fila[0]
            if indice == 0:
                saldo = fila.saldo_previo
                if desde and (fila.movimientos_previos or movimiento is not None):
                    filas.append({
                        "id_movimiento": None, "fecha_hora": None, "codigo": None,
                        "tipo": "SALDO_INICIAL", "entrada": None, "salida": None,
                        "saldo": format(saldo, ".4f"), "usuario": None, "detalle": None,
                    })
            if movimiento is None:
                continue
            es_ingreso = movimiento.tipo == "INGRESO"
            cantidad = movimiento.cantidad_base
            saldo += cantidad if es_ingreso else -cantidad
            filas.append({
                "id_movimiento": movimiento.id_movimiento,
                "fecha_hora": movimiento.fecha_hora.replace(tzinfo=timezone.utc).isoformat(),
                "codigo": movimiento.codigo,
                "tipo": movimiento.tipo,
                "entrada": format(cantidad, ".4f") if es_ingreso else None,
                "salida": format(cantidad, ".4f") if not es_ingreso else None,
                "saldo": format(saldo, ".4f"),
                "usuario": fila.usuario,
                "detalle": {
                    "proveedor": fila.proveedor, "factura": fila.factura,
                } if es_ingreso else {"frente": fila.frente, "solicitante": fila.solicitante},
            })
        return {
            "id_material": material.id_material,
            "sku": material.sku,
            "producto": material.nombre,
            "unidad_base": unidad.nombre if unidad else None,
            "almacen": destino.nombre if destino else None,
            "desde": desde.isoformat() if desde else None,
            "hasta": hasta.isoformat() if hasta else None,
            "filas": filas,
        }
