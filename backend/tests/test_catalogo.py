import os
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import select
from werkzeug.security import generate_password_hash

from app import create_app
from app.extensions import db
from app.models import Almacen, ConversionUnidad, FrenteObra, Ingreso, Material, Movimiento
from app.models import Proveedor, Salida, Stock, UnidadMedida, Usuario
from app.services.proveedor_service import validar_ruc
from app.utils.api import ErrorApi


@pytest.mark.parametrize("ruc", ["20L9", "01999990119", "20999990110", "２０９９９９９０１１９"])
def test_ruc_invalido(ruc):
    with pytest.raises(ErrorApi) as error:
        validar_ruc(ruc)
    assert error.value.estado == 400
    assert error.value.respuesta["codigo"] == "RUC_INVALIDO"


@pytest.fixture(scope="module")
def app():
    if os.getenv("VOZSTOCK_TEST_POSTGRES") != "1":
        pytest.skip("Requiere una base PostgreSQL de pruebas con la migración aplicada.")

    aplicacion = create_app()
    aplicacion.config.update(TESTING=True, JWT_SECRET_KEY="clave-de-pruebas-para-jwt-de-vozstock")
    aplicacion.config.update(ADMIN_NOMBRE="QA", ADMIN_CORREO="qa@example.test", ADMIN_CONTRASENA="qa-catalogo")
    for _ in range(2):
        resultado = aplicacion.test_cli_runner().invoke(args=["seed"])
        assert resultado.exit_code == 0, resultado.output
    return aplicacion


def autenticar(cliente, correo, contrasena):
    respuesta = cliente.post("/api/auth/login", json={"correo": correo, "contrasena": contrasena})
    assert respuesta.status_code == 200
    return {"Authorization": f"Bearer {respuesta.json['access_token']}"}


@pytest.fixture
def admin(app):
    return autenticar(app.test_client(), app.config["ADMIN_CORREO"], app.config["ADMIN_CONTRASENA"])


@pytest.fixture
def perfiles(app):
    clientes = {}
    with app.app_context():
        for rol in ("ALMACENERO", "GERENCIA"):
            correo = f"{uuid4().hex}@example.test"
            db.session.add(Usuario(
                nombre=rol, correo=correo, rol=rol, contrasena_hash=generate_password_hash("qa")
            ))
            db.session.commit()
            clientes[rol] = autenticar(app.test_client(), correo, "qa")
    return clientes


def ids_catalogo(cliente, headers):
    unidades = cliente.get("/api/unidades", headers=headers).json
    almacen = cliente.get("/api/almacenes", headers=headers).json[0]
    return {item["nombre"]: item["id_unidad"] for item in unidades}, almacen["id_almacen"]


def test_sesion_y_permisos(app, admin, perfiles):
    cliente = app.test_client()
    assert cliente.get("/api/materiales").json["codigo"] == "SESION_REQUERIDA"
    invalido = cliente.get("/api/materiales", headers={"Authorization": "Bearer token-invalido"})
    assert invalido.status_code == 401
    assert invalido.json["codigo"] == "SESION_INVALIDA"
    assert cliente.get("/api/auth/me", headers=admin).json["rol"] == "ADMINISTRADOR"
    for correo in (app.config["ADMIN_CORREO"], "no-registrado@example.test"):
        respuesta = cliente.post("/api/auth/login", json={"correo": correo, "contrasena": "incorrecta"})
        assert respuesta.status_code == 401
        assert respuesta.json["codigo"] == "CREDENCIALES_INVALIDAS"

    almacen = perfiles["ALMACENERO"]
    denegado = cliente.post("/api/proveedores", json={}, headers=almacen)
    assert denegado.status_code == 403
    assert denegado.json["codigo"] == "ROL_INSUFICIENTE"
    assert cliente.post("/api/frentes", json={}, headers=almacen).status_code == 403
    gerencia = perfiles["GERENCIA"]
    assert cliente.post("/api/materiales", json={}, headers=gerencia).status_code == 403
    for ruta in ("/frentes", "/proveedores", "/materiales", "/unidades", "/almacenes"):
        assert cliente.get(f"/api{ruta}", headers=gerencia).status_code == 200


def test_alta_edicion_desactivacion_y_restriccion_de_frente(app, admin):
    cliente = app.test_client()
    nombre = f"Frente QA {uuid4().hex}"
    alta = cliente.post("/api/frentes", headers=admin, json={"nombre": nombre})
    assert alta.status_code == 201
    assert alta.json["activo"] is True
    identificador = alta.json["id_frente"]
    url = f"/api/frentes/{identificador}"
    duplicado = cliente.post("/api/frentes", headers=admin, json={"nombre": f" {nombre.upper()} "})
    assert duplicado.status_code == 409
    assert duplicado.json["codigo"] == "FRENTE_DUPLICADO"

    nuevo_nombre = f"{nombre} editado"
    edicion = cliente.put("/api/frentes", headers=admin, json={
        "id_frente": identificador, "nombre": nuevo_nombre,
    })
    assert edicion.json["nombre"] == nuevo_nombre

    with app.app_context():
        movimiento = Movimiento(tipo="SALIDA", cantidad=1, cantidad_base=1, unidad="unidad")
        db.session.add(movimiento)
        db.session.flush()
        db.session.add(Salida(id_movimiento=movimiento.id_movimiento, id_frente=identificador, solicitante="QA"))
        db.session.commit()

    bloqueo = cliente.delete(url, headers=admin)
    assert bloqueo.status_code == 409
    assert bloqueo.json["codigo"] == "FRENTE_EN_USO"
    assert cliente.patch(f"{url}/desactivar", headers=admin).json["activo"] is False
    activos = cliente.get("/api/frentes?activos=true", headers=admin).json
    assert identificador not in {item["id_frente"] for item in activos}

    libre = cliente.post("/api/frentes", headers=admin, json={"nombre": f"{nombre} libre"}).json
    assert cliente.delete(f"/api/frentes/{libre['id_frente']}", headers=admin).status_code == 204


def test_busqueda_ruc_duplicado_y_proveedor_con_ingresos(app, admin):
    cliente = app.test_client()
    demo = cliente.get("/api/proveedores?q=ferreteria", headers=admin).json[0]
    validar_ruc(demo["ruc"])
    por_ruc = cliente.get(f"/api/proveedores?q={demo['ruc']}", headers=admin)
    assert por_ruc.json == [demo]
    duplicado = cliente.post("/api/proveedores", headers=admin, json={
        "ruc": demo["ruc"], "razon_social": "Duplicado",
    })
    assert duplicado.status_code == 409
    assert duplicado.json["codigo"] == "RUC_DUPLICADO"
    invalido = cliente.post("/api/proveedores", headers=admin, json={
        "ruc": f"{demo['ruc'][:-1]}0", "razon_social": "RUC incorrecto",
    })
    assert invalido.status_code == 400

    base = f"20{uuid4().int % 100000000:08d}"
    suma = sum(int(digito) * peso for digito, peso in zip(base, (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)))
    ruc = f"{base}{(11 - suma % 11) % 10}"
    nuevo = cliente.post("/api/proveedores", headers=admin, json={
        "ruc": ruc, "razon_social": f"Proveedor QA {uuid4().hex}",
    })
    assert nuevo.status_code == 201
    proveedor = nuevo.json
    identificador = proveedor["id_proveedor"]
    edicion = cliente.put("/api/proveedores", headers=admin, json={
        **proveedor, "razon_social": proveedor["razon_social"] + " editado",
    })
    assert edicion.status_code == 200

    with app.app_context():
        movimiento = Movimiento(tipo="INGRESO", cantidad=1, cantidad_base=1, unidad="unidad")
        db.session.add(movimiento)
        db.session.flush()
        db.session.add(Ingreso(
            id_movimiento=movimiento.id_movimiento, id_proveedor=identificador, costo_unitario=1
        ))
        db.session.commit()

    bloqueo = cliente.delete("/api/proveedores", json={"id_proveedor": identificador}, headers=admin)
    assert bloqueo.status_code == 409
    assert bloqueo.json["codigo"] == "PROVEEDOR_EN_USO"


def test_producto_stock_similitud_busqueda_y_edicion(app, perfiles):
    cliente = app.test_client()
    almacen = perfiles["ALMACENERO"]
    unidades, almacen_id = ids_catalogo(cliente, almacen)
    identificador = uuid4().hex[:12]
    producto = {
        "sku": f"QA-M-{identificador}", "nombre": f"Árido {identificador}", "categoria": "Obrá",
        "stock_minimo": "2.50", "id_unidad_base": unidades["kg"], "id_almacen": almacen_id,
    }
    alta = cliente.post("/api/materiales", headers=almacen, json=producto)
    assert alta.status_code == 201
    id_material = alta.json["id_material"]
    id_autor = cliente.get("/api/auth/me", headers=almacen).json["id_usuario"]
    assert alta.json["id_usuario_registro"] == id_autor
    with app.app_context():
        assert db.session.get(Stock, (id_material, almacen_id)).cantidad == Decimal(0)

    similar = {**producto, "sku": f"QA-S-{identificador}", "nombre": f"arido {identificador}"}
    aviso = cliente.post("/api/materiales", headers=almacen, json=similar)
    assert aviso.status_code == 409
    assert aviso.json["codigo"] == "POSIBLE_DUPLICADO"
    assert id_material in {item["id_material"] for item in aviso.json["similares"]}
    with app.app_context():
        assert db.session.scalar(select(Material).where(Material.sku == similar["sku"])) is None

    confirmado = cliente.post("/api/materiales", headers=almacen, json={**similar, "confirmar": True})
    assert confirmado.status_code == 201
    conflicto = cliente.post("/api/materiales", headers=almacen, json={**producto, "confirmar": True})
    assert conflicto.status_code == 409
    assert conflicto.json["codigo"] == "SKU_DUPLICADO"
    filtrados = cliente.get("/api/materiales", query_string={
        "q": f"ARIDO {identificador}", "categoria": "obra",
    }, headers=almacen).json
    assert {item["id_material"] for item in filtrados} == {id_material, confirmado.json["id_material"]}

    cambios = {campo: valor for campo, valor in producto.items() if campo != "id_almacen"}
    editado = cliente.put("/api/materiales", json={
        **cambios, "id_material": id_material, "stock_minimo": "5.25",
    }, headers=almacen)
    assert editado.status_code == 200
    assert editado.json["stock_minimo"] == "5.25"


def test_conversion_y_proteccion_de_unidad_base(app, admin, perfiles):
    cliente = app.test_client()
    unidades, _ = ids_catalogo(cliente, admin)
    material = cliente.get("/api/materiales?q=CAB-THW14", headers=admin).json[0]
    ruta = f"/api/materiales/{material['id_material']}"
    payload = {"id_unidad_origen": unidades["rollo"], "factor": "100.0000"}
    admin_only = cliente.post(f"{ruta}/conversiones", headers=perfiles["ALMACENERO"], json=payload)
    assert admin_only.status_code == 403
    gerencia = perfiles["GERENCIA"]
    listado = cliente.get(f"{ruta}/conversiones", headers=gerencia).json
    assert any(item["factor"] == "100.0000" for item in listado)

    def calcular(unidad, cantidad):
        return cliente.get(f"{ruta}/convertir", headers=gerencia, query_string={
            "unidad": unidades[unidad], "cantidad": cantidad,
        })

    assert calcular("rollo", "2.25").json == {"cantidad_base": "225"}
    assert calcular("metro", "1.40").json == {"cantidad_base": "1.4"}
    assert calcular("bolsa", "1").json["codigo"] == "CONVERSION_NO_CONFIGURADA"
    assert cliente.post(f"{ruta}/conversiones", headers=admin, json=payload).json["codigo"] == "CONVERSION_DUPLICADA"
    assert cliente.post(f"{ruta}/conversiones", headers=admin, json={
        **payload, "id_unidad_origen": unidades["metro"],
    }).json["codigo"] == "UNIDAD_ORIGEN_IGUAL_A_BASE"
    assert cliente.post(f"{ruta}/conversiones", headers=admin, json={**payload, "factor": "0"}).status_code == 400
    nuevo = cliente.post(f"{ruta}/conversiones", headers=admin, json={
        "id_unidad_origen": unidades["caja"], "factor": "2.125",
    })
    assert nuevo.status_code == 201
    assert calcular("caja", "0.25").json["cantidad_base"] == "0.53125"
    assert cliente.delete(f"{ruta}/conversiones", headers=admin, json={
        "id_conversion": nuevo.json["id_conversion"],
    }).status_code == 204

    cambio = {campo: material[campo] for campo in ("sku", "nombre", "marca", "categoria", "stock_minimo")}
    cambio["id_unidad_base"] = unidades["kg"]
    rechazo = cliente.put(ruta, json=cambio, headers=admin)
    assert rechazo.status_code == 409
    assert rechazo.json["codigo"] == "UNIDAD_BASE_EN_USO"


def test_seed_conserva_un_ejemplar_de_cada_dato(app):
    with app.app_context():
        assert len(db.session.scalars(select(Almacen).where(Almacen.nombre == "Almacén principal")).all()) == 1
        assert len(db.session.scalars(select(FrenteObra).where(FrenteObra.nombre.in_(["Frente A", "Frente B"]))).all()) == 2
        rucs = ["20999990119", "20999990127", "20999990135"]
        assert len(db.session.scalars(select(Proveedor).where(Proveedor.ruc.in_(rucs))).all()) == 3
        for ruc in rucs:
            validar_ruc(ruc)
        productos = db.session.scalars(select(Material).where(Material.sku.in_(["CAB-THW14", "CEM-SOL-425"]))).all()
        assert len(productos) == 2
        for producto in productos:
            assert len(db.session.scalars(select(Stock).where(Stock.id_material == producto.id_material)).all()) == 1
            conversiones = db.session.scalars(select(ConversionUnidad).where(
                ConversionUnidad.id_material == producto.id_material
            )).all()
            assert len(conversiones) == (1 if producto.sku == "CAB-THW14" else 0)
