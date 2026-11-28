from flask import current_app
from flask_jwt_extended import create_access_token
from werkzeug.security import check_password_hash, generate_password_hash

from ..repositories.usuario_repository import por_correo
from ..utils.api import ErrorApi


HASH_DE_REFERENCIA = generate_password_hash("sin-cuenta-asociada")


class AuthService:
    def iniciar_sesion(self, correo, contrasena):
        usuario = None if "\x00" in correo else por_correo(correo.strip().lower())
        hash_actual = usuario.contrasena_hash if usuario else HASH_DE_REFERENCIA
        if not check_password_hash(hash_actual, contrasena) or usuario is None:
            raise ErrorApi("Correo o contraseña incorrectos.", 401, "CREDENCIALES_INVALIDAS")

        if not (current_app.config["JWT_SECRET_KEY"] or current_app.secret_key):
            raise ErrorApi("El servicio de sesión no está configurado.", 503, "SESION_NO_CONFIGURADA")

        token = create_access_token(
            identity=str(usuario.id_usuario), additional_claims={"rol": usuario.rol}
        )
        return usuario, token
