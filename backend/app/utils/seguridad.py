from functools import wraps

from flask_jwt_extended import current_user, verify_jwt_in_request

from ..extensions import jwt
from ..models import Usuario
from ..repositories.persistencia import obtener
from .api import ErrorApi


@jwt.user_lookup_loader
def cargar_usuario(_headers, payload):
    try:
        identificador = int(payload["sub"])
    except (KeyError, ValueError, TypeError):
        return None
    if 1 <= identificador <= 2147483647:
        return obtener(Usuario, identificador)
    return None


@jwt.unauthorized_loader
def token_ausente(_razon):
    return {"error": "Inicia sesión para continuar.", "codigo": "SESION_REQUERIDA"}, 401


@jwt.invalid_token_loader
def token_invalido(_razon):
    return {"error": "La sesión no es válida.", "codigo": "SESION_INVALIDA"}, 401


@jwt.expired_token_loader
def token_vencido(_headers, _payload):
    return {"error": "La sesión ha vencido.", "codigo": "SESION_VENCIDA"}, 401


@jwt.user_lookup_error_loader
def usuario_inexistente(_headers, _payload):
    return token_invalido(None)


def requiere_rol(*roles):
    def decorar(accion):
        @wraps(accion)
        def protegida(*args, **kwargs):
            verify_jwt_in_request()
            # Consultar el rol actual protege tokens emitidos antes de un cambio de rol.
            if current_user.rol not in roles:
                raise ErrorApi("No tienes permiso para esta acción.", 403, "ROL_INSUFICIENTE")
            return accion(*args, **kwargs)

        return protegida

    return decorar
