import os
from time import perf_counter
from uuid import uuid4

import pytest
from flask_jwt_extended import create_access_token
from sqlalchemy import func, select

from app import create_app
from app.extensions import db
from app.models import Material, Movimiento
from app.repositories.demo_repository import movimientos_demo
from app.repositories.usuario_repository import por_correo


@pytest.mark.skipif(
    os.getenv("VOZSTOCK_TEST_RENDIMIENTO") != "1",
    reason="Requiere la base PostgreSQL de pruebas con 5000 movimientos de seed-demo.",
)
def test_reportes_en_menos_de_tres_segundos():
    app = create_app()
    app.config.update(TESTING=True, JWT_SECRET_KEY=uuid4().hex + uuid4().hex)
    with app.app_context():
        usuario = por_correo("almacenero.demo@vozstock.test")
        assert usuario is not None, "Ejecuta flask seed-demo --movimientos 5000."
        total = len(movimientos_demo(usuario.id_usuario))
        assert total >= 5000, f"Solo existen {total} movimientos de demostración."
        kardex = db.session.execute(
            select(Material.id_material, func.count(Movimiento.id_movimiento).label("filas"))
            .join(Movimiento, Movimiento.id_material == Material.id_material)
            .where(Material.sku.startswith("VZ-DEMO-"), Movimiento.id_usuario == usuario.id_usuario)
            .group_by(Material.id_material)
            .order_by(func.count(Movimiento.id_movimiento).desc(), Material.id_material)
            .limit(1)
        ).one()
        administrador = por_correo(app.config["ADMIN_CORREO"].strip().lower())
        assert administrador is not None
        headers = {"Authorization": f"Bearer {create_access_token(identity=str(administrador.id_usuario))}"}

    cliente = app.test_client()
    rutas = {
        "Kardex": f"/api/reportes/kardex/{kardex.id_material}",
        "Inventario": "/api/reportes/inventario",
        "Valorización": "/api/reportes/valorizacion",
    }
    print(f"Base de referencia: {total} movimientos de demostración. Kardex: {kardex.filas} movimientos.")
    for nombre, ruta in rutas.items():
        tiempos = []
        for _ in range(5):
            inicio = perf_counter()
            respuesta = cliente.get(ruta, headers=headers)
            assert respuesta.status_code == 200
            assert respuesta.get_json()
            tiempos.append(perf_counter() - inicio)
        peor = max(tiempos)
        print(f"{nombre}: {peor:.4f} s (máximo de {len(tiempos)})")
        assert peor < 3, f"{nombre}: {peor:.4f} s"
