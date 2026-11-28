from app import create_app
from app.extensions import db


def test_configura_postgresql_con_psycopg(monkeypatch):
    monkeypatch.setenv("POSTGRES_USER", "vozstock_pruebas")
    monkeypatch.setenv("POSTGRES_PASSWORD", "pass@word:/")
    monkeypatch.setenv("POSTGRES_DB", "vozstock_pruebas")

    with create_app().app_context():
        url = db.engine.url
        assert url.drivername == "postgresql+psycopg"
        assert url.username == "vozstock_pruebas"
        assert url.password == "pass@word:/"
        assert url.database == "vozstock_pruebas"


def test_responde_con_json_para_una_ruta_inexistente():
    respuesta = create_app().test_client().get("/api/inexistente")

    assert respuesta.status_code == 404
    assert isinstance(respuesta.json["error"], str)


def test_seed_rechaza_credenciales_incompletas(monkeypatch):
    monkeypatch.setenv("ADMIN_CONTRASENA", "")
    resultado = create_app().test_cli_runner().invoke(args=["seed"])

    assert resultado.exit_code == 1
    assert "ADMIN_CONTRASENA" in resultado.output
