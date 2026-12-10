import pytest
from sqlalchemy import func, select

from app.models import Ubicacion
from app.core.config import settings


def payload(imei: str = "123456789012345", position_id: int = 5001):
    return {
        "device": {"uniqueId": imei, "name": "Unidad 14"},
        "position": {
            "id": position_id,
            "latitude": 19.4326,
            "longitude": -99.1332,
            "speed": 42.5,
            "course": 275.0,
            "attributes": {"ignition": True},
            "fixTime": "2026-11-29T12:00:00.000Z",
        },
    }


def test_webhook_rechaza_secreto_incorrecto(cliente, sesion):
    from conftest import crear_catalogo

    crear_catalogo(sesion)
    respuesta = cliente.post(
        "/webhooks/traccar", json=payload(), headers={"X-Traccar-Secret": "incorrecto"}
    )
    assert respuesta.status_code == 401
    assert sesion.scalar(select(func.count()).select_from(Ubicacion)) == 0


def test_webhook_guarda_posicion_y_deduplica_reintentos(cliente, sesion):
    from conftest import crear_catalogo

    crear_catalogo(sesion)
    headers = {"X-Traccar-Secret": settings.traccar_shared_secret}

    primera = cliente.post("/webhooks/traccar", json=payload(), headers=headers)
    assert primera.status_code == 204
    reintento = cliente.post("/webhooks/traccar", json=payload(), headers=headers)
    assert reintento.status_code == 204

    assert sesion.scalar(select(func.count()).select_from(Ubicacion)) == 1
    ubicacion = sesion.scalar(select(Ubicacion))
    # Traccar envía nudos; el backend debe guardar km/h (42.5 kn ≈ 78.71 km/h).
    assert ubicacion.velocidad == pytest.approx(42.5 * 1.852)
    assert ubicacion.rumbo == 275.0
    assert ubicacion.ignicion is True
    assert ubicacion.traccar_position_id == 5001


def test_webhook_ignora_imei_desconocido(cliente, sesion):
    from conftest import crear_catalogo

    crear_catalogo(sesion)
    respuesta = cliente.post(
        "/webhooks/traccar",
        json=payload(imei="000000000000000", position_id=6000),
        headers={"X-Traccar-Secret": settings.traccar_shared_secret},
    )
    assert respuesta.status_code == 204
    assert sesion.scalar(select(func.count()).select_from(Ubicacion)) == 0
