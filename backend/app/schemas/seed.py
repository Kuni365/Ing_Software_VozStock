from marshmallow import Schema, fields, validate


class AdminInicialSchema(Schema):
    nombre = fields.String(required=True, validate=validate.Length(min=1, max=100))
    correo = fields.Email(required=True, validate=validate.Length(max=100))
    contrasena = fields.String(required=True, validate=validate.Length(min=1))
