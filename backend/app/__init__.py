from pathlib import Path

from flask import Flask
from werkzeug.exceptions import HTTPException

from .commands import seed
from .config import load_config
from .extensions import cors, db, jwt, migrate


def create_app():
    app = Flask(__name__)
    app.config.from_mapping(load_config())

    db.init_app(app)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/api/.*": {"origins": app.config["CORS_ORIGINS"]}})

    migrations_dir = Path(__file__).resolve().parents[1] / "migrations"
    migrate.init_app(app, db, directory=str(migrations_dir), compare_server_default=True)
    app.cli.add_command(seed)

    @app.errorhandler(HTTPException)
    def responder_error(error):
        response = error.get_response()
        response.set_data(app.json.dumps({"error": error.description}))
        response.mimetype = "application/json"
        return response

    return app
