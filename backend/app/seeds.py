"""Crea o actualiza el superadmin inicial de forma idempotente."""

import logging

from sqlalchemy import select

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.usuario import Usuario

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def seed_superadmin() -> None:
    email = settings.superadmin_email.lower()
    with SessionLocal() as db:
        usuario = db.scalar(select(Usuario).where(Usuario.email == email))
        if usuario is None:
            db.add(
                Usuario(
                    nombre=settings.superadmin_nombre,
                    email=email,
                    password_hash=hash_password(settings.superadmin_password),
                    rol="superadmin",
                    ruta_id=None,
                )
            )
            accion = "creado"
        else:
            usuario.nombre = settings.superadmin_nombre
            usuario.rol = "superadmin"
            usuario.ruta_id = None
            usuario.password_hash = hash_password(settings.superadmin_password)
            accion = "actualizado"
        db.commit()
    logger.info("Superadmin %s: %s", accion, email)


if __name__ == "__main__":
    seed_superadmin()
