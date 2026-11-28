from decimal import Decimal

from marshmallow import Schema, ValidationError, fields, validate


class Texto(fields.String):
    def _deserialize(self, value, attr, data, **kwargs):
        valor = super()._deserialize(value, attr, data, **kwargs).strip()
        if "\x00" in valor:
            raise ValidationError("No se permite el carácter nulo.")
        return valor


def texto(longitud, minimo=1, **kwargs):
    return Texto(validate=validate.Length(min=minimo, max=longitud), **kwargs)


def id_entero(**kwargs):
    return fields.Integer(strict=True, validate=validate.Range(min=1, max=2147483647), **kwargs)


def decimales(precision, escala, minimo):
    unidad = Decimal(1).scaleb(-escala)
    maximo = Decimal(10) ** (precision - escala) - unidad

    def comprobar(valor):
        if not minimo <= valor <= maximo:
            raise ValidationError(f"Debe estar entre {minimo} y {maximo}.")
        if valor != valor.quantize(unidad):
            raise ValidationError(f"Admite hasta {escala} decimales.")

    return fields.Decimal(required=True, validate=comprobar)


class FrenteSchema(Schema):
    nombre = texto(100, required=True)


class FrenteEditarSchema(FrenteSchema):
    id_frente = id_entero(required=True)


class FrenteFiltroSchema(Schema):
    activos = fields.Boolean(load_default=False)


class ProveedorSchema(Schema):
    ruc = Texto(required=True)
    razon_social = texto(150, required=True)


class ProveedorIdSchema(Schema):
    id_proveedor = id_entero(required=True)


class ProveedorEditarSchema(ProveedorSchema, ProveedorIdSchema):
    pass


class BusquedaSchema(Schema):
    q = texto(150, minimo=0, load_default="")


class MaterialFiltroSchema(BusquedaSchema):
    categoria = texto(60, minimo=0, load_default="")


class MaterialSchema(Schema):
    sku = texto(30, required=True)
    nombre = texto(100, required=True)
    marca = texto(60, minimo=0, allow_none=True, load_default=None)
    categoria = texto(60, required=True)
    id_unidad_base = id_entero(required=True)
    stock_minimo = decimales(12, 2, Decimal(0))
    confirmar = fields.Boolean(load_default=False)


class MaterialRegistrarSchema(MaterialSchema):
    id_almacen = id_entero(required=True)


class MaterialEditarSchema(MaterialSchema):
    id_material = id_entero(required=True)


class ConversionSchema(Schema):
    id_unidad_origen = id_entero(required=True)
    factor = decimales(12, 4, Decimal("0.0001"))


class ConversionIdSchema(Schema):
    id_conversion = id_entero(required=True)


class ConvertirSchema(Schema):
    unidad = fields.Integer(required=True, validate=validate.Range(min=1, max=2147483647))
    cantidad = decimales(12, 2, Decimal(0))


class FrenteRespuesta(Schema):
    id_frente = fields.Integer()
    nombre = fields.String()
    activo = fields.Boolean()


class ProveedorRespuesta(Schema):
    id_proveedor = fields.Integer()
    ruc = fields.String()
    razon_social = fields.String()


class MaterialRespuesta(Schema):
    id_material = fields.Integer()
    sku = fields.String()
    nombre = fields.String()
    marca = fields.String()
    categoria = fields.String()
    stock_minimo = fields.Decimal(as_string=True)
    id_unidad_base = fields.Integer()
    id_usuario_registro = fields.Integer()


class ConversionRespuesta(Schema):
    id_conversion = fields.Integer()
    id_material = fields.Integer()
    id_unidad_origen = fields.Integer()
    factor = fields.Decimal(as_string=True)


class UnidadRespuesta(Schema):
    id_unidad = fields.Integer()
    nombre = fields.String()


class AlmacenRespuesta(Schema):
    id_almacen = fields.Integer()
    nombre = fields.String()
