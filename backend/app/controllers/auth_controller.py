from flask import Blueprint
from flask_jwt_extended import current_user, jwt_required

from ..schemas.auth import LoginSchema, UsuarioRespuesta
from ..services.auth_service import AuthService
from ..utils.api import leer_json


auth_controller = Blueprint("auth", __name__, url_prefix="/api/auth")
auth_service = AuthService()


@auth_controller.post("/login")
def login():
    usuario, token = auth_service.iniciar_sesion(**leer_json(LoginSchema()))
    return {"access_token": token, "usuario": UsuarioRespuesta().dump(usuario)}


@auth_controller.get("/me")
@jwt_required()
def me():
    return UsuarioRespuesta().dump(current_user)
