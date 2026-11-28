import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL


def load_config():
    project_root = Path(__file__).resolve().parents[2]
    load_dotenv(project_root / ".env")

    umbral_similitud = float(os.getenv("MATERIAL_SIMILITUD_UMBRAL", "0.4"))
    if not 0 <= umbral_similitud <= 1:
        raise ValueError("MATERIAL_SIMILITUD_UMBRAL debe estar entre 0 y 1.")

    database_url = URL.create(
        "postgresql+psycopg",
        username=os.getenv("POSTGRES_USER", "vozstock"),
        password=os.getenv("POSTGRES_PASSWORD"),
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=os.getenv("POSTGRES_DB", "vozstock"),
    )
    return {
        "SQLALCHEMY_DATABASE_URI": database_url,
        "MATERIAL_SIMILITUD_UMBRAL": umbral_similitud,
        "SECRET_KEY": os.getenv("SECRET_KEY") or None,
        "JWT_SECRET_KEY": os.getenv("JWT_SECRET_KEY") or None,
        "JWT_ACCESS_TOKEN_EXPIRES": timedelta(
            minutes=int(os.getenv("JWT_ACCESS_TOKEN_MINUTES", "60"))
        ),
        "CORS_ORIGINS": os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(","),
        "ADMIN_NOMBRE": os.getenv("ADMIN_NOMBRE", ""),
        "ADMIN_CORREO": os.getenv("ADMIN_CORREO", ""),
        "ADMIN_CONTRASENA": os.getenv("ADMIN_CONTRASENA", ""),
        "DEMO_CONTRASENA": os.getenv("DEMO_CONTRASENA", ""),
    }
