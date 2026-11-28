import click
from flask import current_app
from flask.cli import with_appcontext
from marshmallow import ValidationError
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from werkzeug.security import generate_password_hash

from .extensions import db
from .models import UnidadMedida, Usuario
from .repositories.seed_repository import sembrar_catalogo
from .schemas.seed import AdminInicialSchema
from .services.demo_service import DemoService
from .utils.api import ErrorApi


UNIDADES_BASICAS = ("unidad", "metro", "rollo", "caja", "bolsa", "kg")


@click.command("seed")
@with_appcontext
def seed():
    """Crea el administrador inicial, las unidades básicas y el catálogo de demostración."""
    config = current_app.config
    try:
        admin = AdminInicialSchema().load(
            {
                "nombre": config["ADMIN_NOMBRE"].strip(),
                "correo": config["ADMIN_CORREO"].strip().lower(),
                "contrasena": config["ADMIN_CONTRASENA"],
            }
        )
    except ValidationError as error:
        raise click.ClickException(
            "Configura ADMIN_NOMBRE, ADMIN_CORREO y ADMIN_CONTRASENA en .env. "
            "Usa un correo válido y respeta las longitudes del esquema."
        ) from error

    # El conflicto por clave única permite repetir el seed sin cambiar usuarios existentes.
    usuario = (
        insert(Usuario)
        .values(
            nombre=admin["nombre"],
            correo=admin["correo"],
            contrasena_hash=generate_password_hash(admin["contrasena"]),
            rol="ADMINISTRADOR",
        )
        .on_conflict_do_nothing(index_elements=[Usuario.correo])
    )
    unidades = (
        insert(UnidadMedida)
        .values([{"nombre": nombre} for nombre in UNIDADES_BASICAS])
        .on_conflict_do_nothing(index_elements=[UnidadMedida.nombre])
    )
    with db.session.begin():
        db.session.execute(usuario)
        administrador = db.session.execute(
            select(Usuario.id_usuario, Usuario.rol).where(Usuario.correo == admin["correo"])
        ).one()
        if administrador.rol != "ADMINISTRADOR":
            raise click.ClickException("Ya existe un usuario con ese correo y otro rol.")
        db.session.execute(unidades)
        sembrar_catalogo(administrador.id_usuario)

    click.echo("Datos iniciales listos.")


@click.command("seed-demo")
@click.option("--movimientos", type=click.IntRange(40, 100000), default=320, show_default=True)
@with_appcontext
@click.pass_context
def seed_demo(contexto, movimientos):
    """Simula ocho semanas de obra en la base de demostración."""
    contrasena = current_app.config["DEMO_CONTRASENA"]
    if not contrasena:
        raise click.ClickException("Configura DEMO_CONTRASENA para las cuentas de demostración.")
    contexto.invoke(seed)
    servicio = DemoService(current_app.config["MATERIAL_SIMILITUD_UMBRAL"])
    try:
        productos, nuevos = servicio.sembrar(contrasena, movimientos)
    except ErrorApi as error:
        raise click.ClickException(str(error)) from error
    click.echo(f"{productos} productos de demostración y {nuevos} movimientos nuevos.")
