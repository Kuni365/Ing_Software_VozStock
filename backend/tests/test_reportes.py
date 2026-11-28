import os
from datetime import datetime, timedelta
from decimal import Decimal
from io import BytesIO
from uuid import uuid4

import pytest
from flask_jwt_extended import create_access_token
from openpyxl import load_workbook
from sqlalchemy import func, select

from app import create_app
from app.extensions import db
from app.models import Almacen, FrenteObra, Ingreso, Material, Movimiento, Proveedor, Salida
from app.models import Stock, UnidadMedida, Usuario
from app.repositories import demo_repository
from app.services import demo_service


@pytest.fixture(scope="module")
def app():
    if os.getenv("VOZSTOCK_TEST_POSTGRES") != "1":
        pytest.skip("Requiere una base PostgreSQL 18 de pruebas con migraciones.")
    aplicacion = create_app()
    aplicacion.config.update(
        TESTING=True, JWT_SECRET_KEY=uuid4().hex + uuid4().hex,
        ADMIN_NOMBRE="QA", ADMIN_CORREO="qa@example.test", ADMIN_CONTRASENA="qa-catalogo",
    )
    resultado = aplicacion.test_cli_runner().invoke(args=["seed"])
    assert resultado.exit_code == 0, resultado.output
    return aplicacion


@pytest.fixture
def datos(app):
    with app.app_context():
        sufijo = uuid4().hex[:10]
        roles = ("ADMINISTRADOR", "INGENIERO_RESIDENTE", "GERENCIA", "ALMACENERO")
        usuarios = {
            rol: Usuario(
                nombre=f"Persona {rol}", correo=f"{rol.lower()}-{sufijo}@example.test",
                contrasena_hash="hash-de-prueba-no-utilizado", rol=rol,
            )
            for rol in roles
        }
        almacenes = [Almacen(nombre=f"QA {n} {sufijo}") for n in (1, 2)]
        db.session.add_all([*usuarios.values(), *almacenes])
        db.session.flush()
        datos = {
            "categoria": f"Categoría {sufijo}",
            "almacenes": [almacen.id_almacen for almacen in almacenes],
            "unidad": db.session.scalar(select(UnidadMedida.id_unidad).where(UnidadMedida.nombre == "kg")),
            "proveedor": db.session.scalar(select(Proveedor.id_proveedor).limit(1)),
            "frente": db.session.scalar(select(FrenteObra.id_frente).where(FrenteObra.activo).limit(1)),
            "usuarios": {rol: usuario.id_usuario for rol, usuario in usuarios.items()},
            "headers": {
                rol: {"Authorization": f"Bearer {create_access_token(identity=str(usuario.id_usuario))}"}
                for rol, usuario in usuarios.items()
            },
        }
        db.session.commit()
        return datos


def producto(app, datos, *, saldos=(), minimo="5", categoria=None):
    with app.app_context():
        sku = "RPT-" + uuid4().hex[:12]
        material = Material(
            sku=sku, nombre="Árido de prueba", categoria=categoria or datos["categoria"],
            id_unidad_base=datos["unidad"], stock_minimo=Decimal(minimo),
        )
        db.session.add(material)
        db.session.flush()
        id_material = material.id_material
        for id_almacen, cantidad, costo in saldos:
            db.session.add(Stock(
                id_material=id_material, id_almacen=id_almacen,
                cantidad=Decimal(cantidad), costo_unitario=Decimal(costo),
            ))
        db.session.commit()
        return id_material, sku


def test_inventario_filtra_igual_y_menor_al_minimo_y_muestra_almacenes(app, datos):
    primero, segundo = datos["almacenes"]
    igual, sku = producto(app, datos, saldos=[(primero, "2", "1"), (segundo, "3", "1")])
    menor, _ = producto(app, datos, saldos=[(primero, "1", "1")])
    mayor, _ = producto(app, datos, saldos=[(segundo, "8", "1")])
    headers = datos["headers"]["INGENIERO_RESIDENTE"]
    cliente = app.test_client()

    todos = cliente.get("/api/reportes/inventario", headers=headers, query_string={
        "categoria": datos["categoria"], "q": "arido",
    })
    assert todos.status_code == 200
    assert {fila["id_material"] for fila in todos.json} == {igual, menor, mayor}

    bajos = cliente.get("/api/reportes/inventario", headers=headers, query_string={
        "categoria": datos["categoria"], "stock_bajo": "true",
    })
    por_id = {fila["id_material"]: fila for fila in bajos.json}
    assert set(por_id) == {igual, menor}
    assert por_id[igual]["stock_total"] == por_id[igual]["stock_minimo"] == "5.00"
    assert por_id[menor]["stock_total"] == "1.00"
    assert por_id[igual]["unidad_base"] == "kg"
    saldos = {fila["id_almacen"]: fila["cantidad"] for fila in por_id[igual]["almacenes"]}
    assert saldos[primero] == "2.00" and saldos[segundo] == "3.00"
    por_sku = cliente.get("/api/reportes/inventario", headers=headers, query_string={"q": sku.lower()})
    assert [fila["id_material"] for fila in por_sku.json] == [igual]


def test_inventario_requiere_rol_tecnico(app, datos):
    cliente = app.test_client()
    for rol in ("GERENCIA", "ALMACENERO"):
        respuesta = cliente.get("/api/reportes/inventario", headers=datos["headers"][rol])
        assert respuesta.status_code == 403
        assert respuesta.json["codigo"] == "ROL_INSUFICIENTE"


def crear_movimiento(app, datos, id_material, tipo, cantidad, fecha, *, almacen=None, anulado=False):
    with app.app_context():
        movimiento = Movimiento.registrar(
            tipo=tipo, id_material=id_material, id_almacen=almacen or datos["almacenes"][0],
            id_usuario=datos["usuarios"]["ALMACENERO"], cantidad=Decimal(cantidad),
            cantidad_base=Decimal(cantidad), unidad="kg", anulado=anulado,
            fecha_hora=datetime.fromisoformat(fecha),
        )
        if tipo == "INGRESO":
            detalle = Ingreso(
                movimiento=movimiento, id_proveedor=datos["proveedor"],
                costo_unitario=Decimal("1.50"), nro_factura="F-1",
            )
        else:
            detalle = Salida(movimiento=movimiento, id_frente=datos["frente"], solicitante="=Ana García")
        db.session.add(detalle)
        db.session.flush()
        codigo = movimiento.codigo
        db.session.commit()
        return codigo


def test_kardex_filtra_fechas_almacen_y_anulados_con_saldo_inicial(app, datos):
    id_material, _ = producto(app, datos)
    crear_movimiento(app, datos, id_material, "INGRESO", "8", "2026-05-01T04:59:59")
    primero = crear_movimiento(app, datos, id_material, "INGRESO", "2.88", "2026-05-01T05:00:00")
    segundo = crear_movimiento(app, datos, id_material, "SALIDA", "3", "2026-05-01T05:00:00")
    crear_movimiento(app, datos, id_material, "INGRESO", "50", "2026-05-01T06:00:00", anulado=True)
    crear_movimiento(app, datos, id_material, "INGRESO", "20", "2026-05-01T07:00:00", almacen=datos["almacenes"][1])
    crear_movimiento(app, datos, id_material, "INGRESO", "10", "2026-05-02T05:00:00")
    cliente = app.test_client()
    headers = datos["headers"]["INGENIERO_RESIDENTE"]
    ruta = f"/api/reportes/kardex/{id_material}"
    filtros = {"desde": "2026-05-01", "hasta": "2026-05-01", "almacen": datos["almacenes"][0]}

    consulta = cliente.get(ruta, headers=headers, query_string=filtros)
    assert consulta.status_code == 200
    assert consulta.json["unidad_base"] == "kg"
    filas = consulta.json["filas"]
    assert [fila["tipo"] for fila in filas] == ["SALDO_INICIAL", "INGRESO", "SALIDA"]
    assert [fila["codigo"] for fila in filas] == [None, primero, segundo]
    assert [fila["saldo"] for fila in filas] == ["8.0000", "10.8800", "7.8800"]
    assert filas[1]["entrada"] == "2.8800"
    assert filas[1]["usuario"] == "Persona ALMACENERO"
    assert filas[1]["detalle"]["factura"] == "F-1"
    assert filas[2]["salida"] == "3.0000"
    assert filas[2]["detalle"]["solicitante"] == "=Ana García"

    excel = cliente.get(ruta + "/excel", headers=headers, query_string=filtros)
    assert excel.status_code == 200
    assert excel.mimetype.endswith("spreadsheetml.sheet")
    libro = load_workbook(BytesIO(excel.data), read_only=True)
    try:
        hoja = libro["Kardex"]
        celdas = list(hoja.iter_rows(min_row=6, max_col=12))
        assert [fila[1].value for fila in celdas] == [None, primero, segundo]
        assert [Decimal(str(fila[5].value)) for fila in celdas] == [
            Decimal(fila["saldo"]) for fila in filas
        ]
        assert all(fila[6].value == "kg" for fila in celdas)
        assert celdas[1][0].value == datetime(2026, 5, 1)
        assert celdas[2][11].value == "=Ana García" and celdas[2][11].data_type == "s"
    finally:
        libro.close()


def test_kardex_sin_movimientos_y_filtros_invalidos(app, datos):
    id_material, _ = producto(app, datos)
    cliente = app.test_client()
    headers = datos["headers"]["ADMINISTRADOR"]
    ruta = f"/api/reportes/kardex/{id_material}"
    assert cliente.get(ruta + "?almacen=&desde=&hasta=", headers=headers).json["filas"] == []
    assert cliente.get(ruta + "?desde=2026-05-01", headers=headers).json["filas"] == []
    error = cliente.get(ruta + "?desde=2026-05-02&hasta=2026-05-01", headers=headers)
    assert error.status_code == 400
    assert error.json["codigo"] == "RANGO_FECHAS_INVALIDO"
    denegado = cliente.get(ruta + "/excel", headers=datos["headers"]["GERENCIA"])
    assert denegado.status_code == 403


def test_valorizacion_total_por_categoria_y_participaciones(app, datos):
    cliente = app.test_client()
    gerencia = datos["headers"]["GERENCIA"]
    ruta = "/api/reportes/valorizacion"
    base = Decimal(cliente.get(ruta, headers=gerencia).json["valor_total"])
    primero, segundo = datos["almacenes"]
    categoria_a, categoria_b = datos["categoria"], datos["categoria"] + " otra"
    producto(app, datos, saldos=[(primero, "2", "10")])
    producto(app, datos, saldos=[(primero, "1", "2.50"), (segundo, "3", "2.50")], minimo="3")
    producto(app, datos, saldos=[(segundo, "3", "5")], categoria=categoria_b)

    resultado = cliente.get(ruta, headers=gerencia)
    assert resultado.status_code == 200
    reporte = resultado.json
    assert Decimal(reporte["valor_total"]) == base + 2 * 10 + 4 * Decimal("2.50") + 3 * 5
    assert sum(Decimal(fila["participacion"]) for fila in reporte["categorias"]) == 100
    categorias = {fila["categoria"]: fila for fila in reporte["categorias"]}
    assert categorias[categoria_b]["valor"] == "15.00"

    filtrado = cliente.get(ruta, headers=gerencia, query_string={"categoria": categoria_a.upper()}).json
    assert filtrado["valor_total"] == reporte["valor_total"]
    assert filtrado["valor_filtrado"] == "30.00"
    assert filtrado["categorias"] == [categorias[categoria_a]]
    assert filtrado["participacion_filtrada"] == categorias[categoria_a]["participacion"]
    assert filtrado["productos_con_stock"] == 2
    assert filtrado["productos_stock_bajo"] == 1


def test_valorizacion_rechaza_roles_sin_permiso(app, datos):
    cliente = app.test_client()
    ruta = "/api/reportes/valorizacion"
    for rol in ("ALMACENERO", "INGENIERO_RESIDENTE"):
        respuesta = cliente.get(ruta, headers=datos["headers"][rol])
        assert respuesta.status_code == 403
        assert respuesta.json["codigo"] == "ROL_INSUFICIENTE"
    assert cliente.get(ruta, headers=datos["headers"]["ADMINISTRADOR"]).status_code == 200


def test_seed_demo_conserva_stock_al_repetir_y_cubre_ocho_semanas(app, monkeypatch):
    sufijo = uuid4().hex[:8]
    prefijo_sku = f"QA-DEMO-{sufijo}-"
    cuentas = [
        (nombre, f"{rol.lower()}-{sufijo}@example.test", rol)
        for nombre, _, rol in demo_service.CUENTAS
    ]
    monkeypatch.setattr(demo_service, "CUENTAS", cuentas)
    monkeypatch.setattr(demo_service, "PREFIJO_SKU", prefijo_sku)
    monkeypatch.setattr(demo_repository, "PREFIJO_DEMO", f"QA-{sufijo}-")
    monkeypatch.setitem(app.config, "DEMO_CONTRASENA", uuid4().hex)

    runner = app.test_cli_runner()
    primero = runner.invoke(args=["seed-demo"])
    assert primero.exit_code == 0, primero.output
    assert "20 productos de demostración y 320 movimientos nuevos" in primero.output
    segundo = runner.invoke(args=["seed-demo"])
    assert segundo.exit_code == 0, segundo.output
    assert "20 productos de demostración y 0 movimientos nuevos" in segundo.output

    with app.app_context():
        filtro = Material.sku.startswith(prefijo_sku)
        cantidad, desde, hasta = db.session.execute(
            select(func.count(), func.min(Movimiento.fecha_hora), func.max(Movimiento.fecha_hora))
            .join(Material, Material.id_material == Movimiento.id_material)
            .where(filtro)
        ).one()
        assert cantidad == 320 and hasta - desde == timedelta(weeks=8)
        saldos = db.session.execute(
            select(Stock.cantidad, Stock.costo_unitario, Material.stock_minimo)
            .join(Material, Material.id_material == Stock.id_material)
            .where(filtro)
        ).all()
        assert len(saldos) == 20
        assert sum(fila.cantidad <= fila.stock_minimo for fila in saldos) == 5
        assert all(fila.cantidad > 0 and fila.costo_unitario > 0 for fila in saldos)
