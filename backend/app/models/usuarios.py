from sqlalchemy import CheckConstraint, Identity, String
from sqlalchemy.orm import Mapped, mapped_column

from ..extensions import db


class Usuario(db.Model):
    __tablename__ = "usuario"
    __table_args__ = (
        CheckConstraint(
            "rol IN ('ADMINISTRADOR', 'ALMACENERO', 'INGENIERO_RESIDENTE', 'GERENCIA')",
            name="ck_usuario_rol",
        ),
    )

    id_usuario: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    correo: Mapped[str] = mapped_column(String(100), unique=True)
    contrasena_hash: Mapped[str] = mapped_column(String(255))
    rol: Mapped[str] = mapped_column(String(30))
