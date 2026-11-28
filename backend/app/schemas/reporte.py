from marshmallow import Schema, fields, pre_load, validate

from .catalogo import MaterialFiltroSchema, texto


class InventarioFiltroSchema(MaterialFiltroSchema):
    stock_bajo = fields.Boolean(load_default=False)


class KardexFiltroSchema(Schema):
    almacen = fields.Integer(load_default=None, validate=validate.Range(min=1, max=2147483647))
    desde = fields.Date(load_default=None)
    hasta = fields.Date(load_default=None)

    @pre_load
    def omitir_filtros_vacios(self, datos, **_):
        return {campo: valor for campo, valor in datos.items() if valor != ""}


class ValorizacionFiltroSchema(Schema):
    categoria = texto(60, minimo=0, load_default="")
