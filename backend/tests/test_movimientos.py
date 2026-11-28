import os
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier, current_thread
from uuid import uuid4

import pytest
from flask_jwt_extended import create_access_token
from sqlalchemy import event, func, select

from app import create_app
from app.extensions import db
from app.models import Almacen, ConversionUnidad, FrenteObra, Ingreso, Material, Movimiento
from app.models import Proveedor, Salida, Stock, UnidadMedida, Usuario


@pytest.fixture(scope="module")
def app():
    if os.getenv("VOZSTOCK_TEST_POSTGRES") != "1":
        pytest.skip("Requiere PostgreSQL 18 de pruebas con la migración aplicada.")

    aplicacion = create_app()
    aplicacion.config.update(TESTING=True, JWT_SECRET_KEY="clave-de-pruebas-sprint-tres-vozstock")
    aplicacion.config.update(
        ADMIN_NOMBRE="QA", ADMIN_CORREO="qa@example.test", ADMIN_CONTRASENA="qa-catalogo"
    )
    resultado = aplicacion.test_cli_runner().invoke(args=["seed"])
    assert resultado.exit_code == 0, resultado.output
    return aplicacion


def headers_para(identificador):
    return {"Authorization": f"Bearer {create_access_token(identity=str(identificador))}"}


@pytest.fixture
def escenario(app):
    with app.app_context():
        sufijo = uuid4().hex[:12]
        usuario = Usuario(
            nombre="Almacenero de pruebas", correo=f"{sufijo}@example.test",
            contrasena_hash="credencial-no-utilizada-en-pruebas", rol="ALMACENERO",
        )
        almacen = Almacen(nombre=f"Almacén QA {sufijo}")
        frente = FrenteObra(nombre=f"Frente QA {sufijo}")
        unidad_m2 = db.session.scalar(select(UnidadMedida).where(UnidadMedida.nombre == "m²"))
        if unidad_m2 is None:
            unidad_m2 = UnidadMedida(nombre="m²")
            db.session.add(unidad_m2)
        caja = db.session.scalar(select(UnidadMedida).where(UnidadMedida.nombre == "caja"))
        kg = db.session.scalar(select(UnidadMedida).where(UnidadMedida.nombre == "kg"))
        proveedor = db.session.scalar(select(Proveedor).where(Proveedor.ruc == "20999990119"))
        db.session.add_all([usuario, almacen, frente])
        db.session.flush()
        producto = Material(sku=f"MOV-{sufijo}", nombre="Cerámico", id_unidad_base=unidad_m2.id_unidad)
        db.session.add(producto)
        db.session.flush()
        conversion = ConversionUnidad(
            id_material=producto.id_material, id_unidad_origen=caja.id_unidad, factor=Decimal("1.44")
        )
        db.session.add(conversion)
        db.session.commit()
        return {
            "headers": headers_para(usuario.id_usuario),
            "id_usuario": usuario.id_usuario,
            "id_material": producto.id_material,
            "id_almacen": almacen.id_almacen,
            "id_frente": frente.id_frente,
            "id_unidad": unidad_m2.id_unidad,
            "id_caja": caja.id_unidad,
            "id_kg": kg.id_unidad,
            "id_proveedor": proveedor.id_proveedor,
            "id_conversion": conversion.id_conversion,
        }


def datos_ingreso(escenario, **cambios):
    datos = {
        campo: escenario[campo]
        for campo in ("id_material", "id_almacen", "id_unidad", "id_proveedor")
    }
    return {**datos, "cantidad": "2", "costo_unitario": "8.75", **cambios}


def ingresar(cliente, escenario, **cambios):
    return cliente.post(
        "/api/ingresos", headers=escenario["headers"], json=datos_ingreso(escenario, **cambios)
    )


def test_ingreso_base_crea_stock_y_guarda_autor(app, escenario):
    cliente = app.test_client()
    resultado = ingresar(cliente, escenario)
    assert resultado.status_code == 201
    datos = resultado.json
    assert datos["codigo"] == f"ING-{datos['id_movimiento']:06d}"
    assert datos["id_usuario"] == escenario["id_usuario"]
    assert datos["unidad"] == datos["unidad_base"] == "m²"
    assert Decimal(datos["cantidad_base"]) == Decimal("2")
    assert Decimal(datos["stock_resultante"]) == Decimal("2")
    assert datos["fecha_hora"]

    id_material, id_almacen = escenario["id_material"], escenario["id_almacen"]
    saldo = cliente.get(f"/api/materiales/{id_material}/stock", headers=escenario["headers"],
                        query_string={"almacen": id_almacen})
    assert saldo.json == {"cantidad": "2.00", "unidad_base": "m²"}


def test_ingreso_cajas_de_ceramico_conserva_equivalencia_historica(app, escenario):
    cliente = app.test_client()
    ingreso = ingresar(cliente, escenario, id_unidad=escenario["id_caja"])
    assert ingreso.status_code == 201
    assert ingreso.json["unidad"] == "caja"
    assert Decimal(ingreso.json["cantidad_base"]) == Decimal("2.88")

    ingresar(cliente, escenario, cantidad="1")
    with app.app_context():
        conversion = db.session.get(ConversionUnidad, escenario["id_conversion"])
        conversion.factor = Decimal("2")
        db.session.commit()

    detalle = cliente.get(f"/api/movimientos/{ingreso.json['id_movimiento']}", headers=escenario["headers"])
    assert detalle.status_code == 200
    assert Decimal(detalle.json["cantidad_base"]) == Decimal("2.88")
    assert Decimal(detalle.json["stock_resultante"]) == Decimal("2.88")


def test_unidades_permitidas_y_rechazo_de_unidad_sin_conversion(app, escenario):
    cliente = app.test_client()
    ruta = f"/api/materiales/{escenario['id_material']}/unidades"
    opciones = cliente.get(ruta, headers=escenario["headers"]).json
    assert [unidad["nombre"] for unidad in opciones] == ["m²", "caja"]
    assert opciones[0]["es_base"] is True

    respuesta = ingresar(cliente, escenario, id_unidad=escenario["id_kg"])
    assert respuesta.status_code == 400
    assert respuesta.json["codigo"] == "UNIDAD_NO_PERMITIDA"
    assert respuesta.json["unidades_permitidas"] == opciones


@pytest.mark.parametrize(("cantidad", "usa_caja", "codigo"), [
    ("0", False, "CANTIDAD_INVALIDA"),
    ("-1", False, "CANTIDAD_INVALIDA"),
    ("2.01", True, "PRECISION_STOCK_INVALIDA"),
])
def test_cantidad_invalida_no_registra_stock(app, escenario, cantidad, usa_caja, codigo):
    id_unidad = escenario["id_caja"] if usa_caja else escenario["id_unidad"]
    respuesta = ingresar(app.test_client(), escenario, cantidad=cantidad, id_unidad=id_unidad)
    assert respuesta.status_code == 400
    assert respuesta.json["codigo"] == codigo
    with app.app_context():
        assert db.session.get(Stock, (escenario["id_material"], escenario["id_almacen"])) is None
        assert db.session.scalar(select(Movimiento).where(
            Movimiento.id_material == escenario["id_material"]
        )) is None


@pytest.mark.parametrize("campo", ["id_proveedor", "costo_unitario"])
def test_ingreso_requiere_datos_contables(app, escenario, campo):
    datos = datos_ingreso(escenario)
    del datos[campo]
    respuesta = app.test_client().post("/api/ingresos", json=datos, headers=escenario["headers"])
    assert respuesta.status_code == 400
    assert respuesta.json["codigo"] == "ENTRADA_INVALIDA"


def test_costo_total_y_promedio_ponderado_en_unidad_base(app, escenario):
    cliente = app.test_client()
    primero = ingresar(cliente, escenario, cantidad="2", costo_unitario="5")
    assert primero.status_code == 201
    assert Decimal(primero.json["costo_total"]) == Decimal(10)

    # 2 cajas de 1.44 m² aportan 2.88 m² y un valor total de 28.80.
    segundo = ingresar(cliente, escenario, id_unidad=escenario["id_caja"], costo_unitario="14.40")
    assert segundo.status_code == 201
    assert Decimal(segundo.json["costo_total"]) == Decimal("28.80")
    with app.app_context():
        stock = db.session.get(Stock, (escenario["id_material"], escenario["id_almacen"]))
        assert stock.cantidad == Decimal("4.88")
        assert stock.costo_unitario == Decimal("7.95")
        ingreso = db.session.get(Ingreso, segundo.json["id_movimiento"])
        assert ingreso.calcular_costo_total() == Decimal("28.80")


def test_factura_repetida_requiere_confirmacion(app, escenario):
    cliente = app.test_client()
    factura = f"F-{uuid4().hex[:12]}"
    primero = ingresar(cliente, escenario, nro_factura=factura)
    assert primero.status_code == 201
    assert primero.json["nro_factura"] == factura

    repetido = ingresar(cliente, escenario, nro_factura=f" {factura} ")
    assert repetido.status_code == 409
    assert repetido.json["codigo"] == "FACTURA_DUPLICADA"
    confirmado = ingresar(cliente, escenario, nro_factura=factura, confirmar=True)
    assert confirmado.status_code == 201
    assert Decimal(confirmado.json["stock_resultante"]) == Decimal("4")


def datos_salida(escenario, **cambios):
    datos = {
        campo: escenario[campo]
        for campo in ("id_material", "id_almacen", "id_unidad", "id_frente")
    }
    return {**datos, "cantidad": "1", "solicitante": "Ana García", **cambios}


def probar_salida(cliente, escenario, **cambios):
    return cliente.post(
        "/api/salidas", headers=escenario["headers"], json=datos_salida(escenario, **cambios)
    )


def test_salida_descuenta_en_base_y_conserva_costo(app, escenario):
    cliente = app.test_client()
    alta = ingresar(cliente, escenario, id_unidad=escenario["id_caja"], costo_unitario="14.40")
    assert alta.status_code == 201
    salida = probar_salida(cliente, escenario, id_unidad=escenario["id_caja"], motivo="Enchape")
    assert salida.status_code == 201
    assert salida.json["codigo"] == f"SAL-{salida.json['id_movimiento']:06d}"
    assert salida.json["solicitante"] == "Ana García"
    assert salida.json["motivo"] == "Enchape"
    assert Decimal(salida.json["cantidad_base"]) == Decimal("1.44")
    assert Decimal(salida.json["stock_resultante"]) == Decimal("1.44")
    with app.app_context():
        stock = db.session.get(Stock, (escenario["id_material"], escenario["id_almacen"]))
        assert stock.cantidad == Decimal("1.44")
        assert stock.costo_unitario == Decimal("10.00")
        assert db.session.get(Salida, salida.json["id_movimiento"]).id_frente == escenario["id_frente"]

    detalle = cliente.get(f"/api/movimientos/{salida.json['id_movimiento']}", headers=escenario["headers"])
    assert detalle.status_code == 200
    assert detalle.json["solicitante"] == salida.json["solicitante"]
    assert Decimal(detalle.json["stock_resultante"]) == Decimal("1.44")


@pytest.mark.parametrize("campo", ["id_frente", "solicitante"])
def test_salida_requiere_destino_y_solicitante(app, escenario, campo):
    datos = datos_salida(escenario)
    del datos[campo]
    respuesta = app.test_client().post("/api/salidas", headers=escenario["headers"], json=datos)
    assert respuesta.status_code == 400


def test_salida_rechaza_frente_inactivo(app, escenario):
    with app.app_context():
        db.session.get(FrenteObra, escenario["id_frente"]).activo = False
        db.session.commit()

    cliente = app.test_client()
    assert ingresar(cliente, escenario).status_code == 201
    salida = probar_salida(cliente, escenario)
    assert salida.status_code == 400
    assert salida.json["codigo"] == "FRENTE_INACTIVO"
    assert escenario["id_frente"] not in {
        item["id_frente"] for item in cliente.get("/api/frentes?activos=true", headers=escenario["headers"]).json
    }


@pytest.mark.parametrize(("cantidad_ingreso", "stock_base", "stock_cajas"), [
    (None, "0.00", "0.00"),
    ("2.88", "2.88", "2.00"),
])
def test_salida_insuficiente_informa_el_saldo_en_ambas_unidades(
    app, escenario, cantidad_ingreso, stock_base, stock_cajas
):
    cliente = app.test_client()
    if cantidad_ingreso:
        assert ingresar(cliente, escenario, cantidad=cantidad_ingreso).status_code == 201

    respuesta = probar_salida(cliente, escenario, id_unidad=escenario["id_caja"], cantidad="3")
    assert respuesta.status_code == 409
    assert respuesta.json["codigo"] == "STOCK_INSUFICIENTE"
    assert respuesta.json["stock_actual"] == stock_base
    assert respuesta.json["unidad_base"] == "m²"
    assert respuesta.json["stock_unidad_solicitada"] == stock_cajas
    assert respuesta.json["unidad_solicitada"] == "caja"
    with app.app_context():
        assert db.session.scalar(select(func.count()).select_from(Movimiento).where(
            Movimiento.id_material == escenario["id_material"], Movimiento.tipo == "SALIDA"
        )) == 0


def test_dos_salidas_simultaneas_solo_permiten_una(app, escenario):
    assert ingresar(app.test_client(), escenario, cantidad="3").status_code == 201
    barra = Barrier(3)
    hilo_control = current_thread()
    consulta = select(Stock).where(
        Stock.id_material == escenario["id_material"], Stock.id_almacen == escenario["id_almacen"]
    ).with_for_update()

    def observar_bloqueo(_conn, _cursor, sentencia, _params, _contexto, _varios):
        if (
            current_thread() is not hilo_control
            and "FROM stock" in sentencia
            and sentencia.rstrip().endswith("FOR UPDATE")
        ):
            barra.wait(timeout=15)

    def retirar():
        return probar_salida(app.test_client(), escenario, cantidad="2")

    with app.app_context():
        motor = db.engine
        event.listen(motor, "before_cursor_execute", observar_bloqueo)
        try:
            with ThreadPoolExecutor(max_workers=2) as grupo:
                with motor.begin() as conexion:
                    # Retiene la fila hasta que ambas peticiones lleguen al SELECT FOR UPDATE.
                    conexion.execute(consulta)
                    solicitudes = [grupo.submit(retirar) for _ in range(2)]
                    barra.wait(timeout=15)
                respuestas = [solicitud.result(timeout=15) for solicitud in solicitudes]
        finally:
            event.remove(motor, "before_cursor_execute", observar_bloqueo)
        assert sorted(respuesta.status_code for respuesta in respuestas) == [201, 409]
        bloqueo = next(respuesta for respuesta in respuestas if respuesta.status_code == 409)
        assert bloqueo.json["codigo"] == "STOCK_INSUFICIENTE"
        assert bloqueo.json["stock_actual"] == "1.00"

        stock = db.session.get(Stock, (escenario["id_material"], escenario["id_almacen"]))
        assert stock.cantidad == Decimal("1.00")
        assert db.session.scalar(select(func.count()).select_from(Salida).join(Salida.movimiento).where(
            Movimiento.id_material == escenario["id_material"]
        )) == 1
