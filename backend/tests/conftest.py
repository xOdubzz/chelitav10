import os

# La suite usa una base de datos separada; estas variables se leen antes de importar la app.
os.environ["DB_NAME"] = "chelitapp_test"
os.environ.setdefault("DB_HOST", "localhost")
os.environ.setdefault("TRACCAR_SHARED_SECRET", "secreto-de-prueba-0123456789abcdef")
os.environ.setdefault("TRACCAR_ADMIN_TOKEN", "")
os.environ.setdefault("JWT_SECRET", "jwt-de-prueba-0123456789abcdef0123456789abcdef")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, func  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Ruta, Ubicacion, Unidad, Usuario  # noqa: E402


@pytest.fixture()
def sesion():
    engine = create_engine(settings.database_url)
    Base.metadata.create_all(engine)
    SesionTest = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with SesionTest() as db:
        yield db
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture()
def cliente(sesion):
    def override_get_db():
        yield sesion

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def crear_catalogo(db, with_locations: bool = False):
    ruta_a = Ruta(nombre="Ruta A")
    ruta_b = Ruta(nombre="Ruta B")
    db.add_all([ruta_a, ruta_b])
    db.flush()

    admin = Usuario(
        nombre="Admin",
        email="admin@test.example",
        password_hash=hash_password("password123"),
        rol="superadmin",
        ruta_id=None,
    )
    checador = Usuario(
        nombre="Checador",
        email="chec@test.example",
        password_hash=hash_password("password123"),
        rol="checador",
        ruta_id=ruta_a.id,
    )
    db.add_all([admin, checador])
    db.flush()

    unidad_a = Unidad(numero="Unidad 14", imei="123456789012345", ruta_id=ruta_a.id)
    unidad_b = Unidad(numero="Unidad 20", imei="987654321098765", ruta_id=ruta_b.id)
    db.add_all([unidad_a, unidad_b])
    db.flush()

    if with_locations:
        db.add_all(
            [
                Ubicacion(
                    unidad_id=unidad_a.id,
                    geom=func_point(-99.13, 19.43),
                    velocidad=35.5,
                    rumbo=90.0,
                    ignicion=True,
                ),
                Ubicacion(
                    unidad_id=unidad_b.id,
                    geom=func_point(-99.11, 19.41),
                    velocidad=0.0,
                    rumbo=0.0,
                    ignicion=False,
                ),
            ]
        )
        db.commit()
    db.commit()

    return {
        "ruta_a": ruta_a,
        "ruta_b": ruta_b,
        "admin": admin,
        "checador": checador,
        "unidad_a": unidad_a,
        "unidad_b": unidad_b,
    }


def func_point(longitud: float, latitud: float):
    return func.ST_SetSRID(func.ST_MakePoint(longitud, latitud), 4326)
