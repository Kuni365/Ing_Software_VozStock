from decimal import Decimal

from marshmallow import Schema, fields, validate

from .catalogo import decimales, id_entero, texto


class MovimientoSchema(Schema):
    id_material = id_entero(required=True)
    id_almacen = id_entero(required=True)
    id_unidad = id_entero(required=True)
    cantidad = decimales(12, 2, Decimal("-9999999999.99"))


class IngresoSchema(MovimientoSchema):
    id_proveedor = id_entero(required=True)
    costo_unitario = decimales(12, 2, Decimal(0))
    nro_factura = texto(20, minimo=0, allow_none=True, load_default=None)
    confirmar = fields.Boolean(load_default=False)


class SalidaSchema(MovimientoSchema):
    id_frente = id_entero(required=True)
    solicitante = texto(100, required=True)
    motivo = texto(150, minimo=0, allow_none=True, load_default=None)


class StockFiltroSchema(Schema):
    almacen = fields.Integer(required=True, validate=validate.Range(min=1, max=2147483647))
