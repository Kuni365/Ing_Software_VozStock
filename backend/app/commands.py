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
