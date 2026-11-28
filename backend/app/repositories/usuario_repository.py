from sqlalchemy import select

from ..extensions import db
from ..models import Usuario


def por_correo(correo):
    return db.session.scalar(select(Usuario).where(Usuario.correo == correo))
