"""Sincronización de dispositivos con la API administrativa de Traccar."""

import logging
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class TraccarError(Exception):
    """Fallo al crear/consultar un dispositivo en Traccar."""


def _headers() -> dict[str, str]:
    # Traccar acepta Authorization: Bearer para el token de servicio.
    # El token debe mantenerse fuera de logs y no exponerse al cliente.
    return {"Authorization": f"Bearer {settings.traccar_admin_token}"}


def _request(client: httpx.Client, method: str, url: str, **kwargs: Any) -> httpx.Response:
    try:
        return client.request(method, url, **kwargs)
    except httpx.HTTPError as exc:
        raise TraccarError(f"No se pudo contactar a Traccar: {exc.__class__.__name__}") from exc


def _listar_dispositivos(client: httpx.Client) -> list[dict[str, Any]]:
    # `all=true` evita el desbordamiento del ID virtual del token de servicio en 6.18.
    response = _request(client, "GET", "/api/devices", params={"all": "true"}, headers=_headers())
    if response.status_code >= 400:
        raise TraccarError(f"Traccar respondió HTTP {response.status_code} al listar dispositivos")
    data = response.json()
    if not isinstance(data, list):
        raise TraccarError("Respuesta inesperada de Traccar al listar dispositivos")
    return data


def sincronizar_dispositivo(imei: str, nombre: str) -> None:
    """Crea en Traccar el dispositivo con uniqueId = IMEI si no existe ya."""
    if not settings.traccar_admin_token:
        raise TraccarError("TRACCAR_ADMIN_TOKEN no está configurado")

    with httpx.Client(base_url=settings.traccar_base_url, timeout=5.0) as client:
        dispositivos = _listar_dispositivos(client)
        if any(d.get("uniqueId") == imei for d in dispositivos):
            logger.info("Dispositivo Traccar ya existente")
            return

        response = _request(
            client,
            "POST",
            "/api/devices",
            headers=_headers(),
            json={"name": nombre, "uniqueId": imei},
        )
        if response.status_code >= 400:
            raise TraccarError(f"Traccar respondió HTTP {response.status_code} al crear dispositivo")
        logger.info("Dispositivo Traccar creado")


def eliminar_dispositivo(imei: str) -> None:
    """Elimina de Traccar el dispositivo con ese IMEI, si existe."""
    if not settings.traccar_admin_token:
        raise TraccarError("TRACCAR_ADMIN_TOKEN no está configurado")

    with httpx.Client(base_url=settings.traccar_base_url, timeout=5.0) as client:
        dispositivos = _listar_dispositivos(client)
        for dispositivo in dispositivos:
            if dispositivo.get("uniqueId") == imei:
                borrado = _request(
                    client,
                    "DELETE",
                    f"/api/devices/{dispositivo['id']}",
                    headers=_headers(),
                )
                if borrado.status_code >= 400 and borrado.status_code != 404:
                    raise TraccarError(
                        f"Traccar respondió HTTP {borrado.status_code} al eliminar dispositivo"
                    )
                logger.info("Dispositivo Traccar eliminado")
                return
