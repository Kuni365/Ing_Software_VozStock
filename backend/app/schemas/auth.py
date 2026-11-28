from marshmallow import Schema, fields, validate


class LoginSchema(Schema):
    correo = fields.String(required=True, validate=validate.Length(min=1, max=100))
    contrasena = fields.String(required=True, validate=validate.Length(min=1, max=1024))


class UsuarioRespuesta(Schema):
    id_usuario = fields.Integer()
    nombre = fields.String()
    correo = fields.String()
    rol = fields.String()
