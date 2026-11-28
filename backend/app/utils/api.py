from flask import request
from marshmallow import ValidationError


class ErrorApi(Exception):
    def __init__(self, mensaje, estado, codigo, **detalles):
        super().__init__(mensaje)
        self.estado = estado
        self.respuesta = {"error": mensaje, "codigo": codigo, **detalles}


def validar(schema, datos):
    try:
        return schema.load(datos)
    except ValidationError as error:
        campo = next(iter(error.messages))
        mensaje = error.messages[campo][0]
        raise ErrorApi(f"{campo}: {mensaje}", 400, "ENTRADA_INVALIDA") from error


def leer_json(schema, **campos_ruta):
    datos = request.get_json(silent=True)
    if datos is None and campos_ruta and not request.data:
        datos = {}
    if not isinstance(datos, dict):
        raise ErrorApi("Envía un objeto JSON.", 400, "ENTRADA_INVALIDA")
    return validar(schema, {**datos, **campos_ruta})
