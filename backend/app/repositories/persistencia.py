from contextlib import contextmanager

from sqlalchemy.exc import IntegrityError

from ..extensions import db


def obtener(modelo, identificador, *, bloquear=False):
    return db.session.get(modelo, identificador, with_for_update=bloquear)


def agregar(registro):
    db.session.add(registro)


def eliminar(registro):
    db.session.delete(registro)


def asignar_id():
    db.session.flush()


@contextmanager
def escritura(conflictos):
    try:
        yield
        db.session.commit()
    except IntegrityError as error:
        db.session.rollback()
        restriccion = error.orig.diag.constraint_name
        if restriccion in conflictos:
            raise conflictos[restriccion] from error
        raise
    except Exception:
        db.session.rollback()
        raise
