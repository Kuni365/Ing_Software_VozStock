from pathlib import Path

from flask import Flask
from werkzeug.exceptions import HTTPException

from .commands import seed, seed_demo
from .config import load_config
from .controllers.auth_controller import auth_controller
from .controllers.frente_controller import frente_controller
from .controllers.material_controller import material_controller
from .controllers.movimiento_controller import movimiento_controller
from .controllers.proveedor_controller import proveedor_controller
from .controllers.reporte_controller import reporte_controller
from .extensions import cors, db, jwt, migrate
from .utils.api import ErrorApi


def create_app():
    app = Flask(__name__)
    app.config.from_mapping(load_config())

    db.init_app(app)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/api/.*": {"origins": app.config["CORS_ORIGINS"]}})

    migrations_dir = Path(__file__).resolve().parents[1] / "migrations"
    migrate.init_app(app, db, directory=str(migrations_dir), compare_server_default=True)
    app.cli.add_command(seed)
    app.cli.add_command(seed_demo)

    app.register_blueprint(auth_controller)
    app.register_blueprint(frente_controller)
    app.register_blueprint(material_controller)
    app.register_blueprint(movimiento_controller)
    app.register_blueprint(proveedor_controller)
    app.register_blueprint(reporte_controller)

    @app.errorhandler(ErrorApi)
    def responder_error_api(error):
        return error.respuesta, error.estado

    @app.errorhandler(HTTPException)
    def responder_error(error):
        response = error.get_response()
        response.set_data(app.json.dumps({
            "error": error.description,
            "codigo": f"HTTP_{error.code}",
        }))
        response.mimetype = "application/json"
        return response

    return app
