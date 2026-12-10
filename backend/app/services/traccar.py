"""Sincronización de dispositivos con la API administrativa de Traccar."""

import logging

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class TraccarError(Exception):
    """Fallo al crear/consultar un dispositivo en Traccar."""


def _headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {settings.traccar_admin_token}"}


def sincronizar_dispositivo(imei: str, nombre: str) -> None:
    """Crea en Traccar el dispositivo con uniqueId = IMEI si no existe ya."""
    if not settings.traccar_admin_token:
        raise TraccarError("TRACCAR_ADMIN_TOKEN no está configurado")

    with httpx.Client(base_url=settings.traccar_base_url, timeout=5.0) as client:
        # Traccar 6.18 asigna al token de servicio un ID virtual (9e18) que desborda
        # las consultas con filtro de permisos. `all=true` lista todos los dispositivos
        # sin ese filtro (la cuenta de servicio es administradora).
        response = client.get("/api/devices", params={"all": "true"}, headers=_headers())
        if response.status_code >= 400:
            raise TraccarError(f"GET /api/devices → HTTP {response.status_code}")

        dispositivos = response.json()
        if any(d.get("uniqueId") == imei for d in dispositivos):
            logger.info("Dispositivo Traccar ya existente imei=%s", imei)
            return

        response = client.post(
            "/api/devices",
            headers=_headers(),
            json={"name": nombre, "uniqueId": imei},
        )
        if response.status_code >= 400:
            raise TraccarError(
                f"POST /api/devices → HTTP {response.status_code}: {response.text[:200]}"
            )
        logger.info("Dispositivo Traccar creado imei=%s", imei)


def eliminar_dispositivo(imei: str) -> None:
    """Elimina de Traccar el dispositivo con ese IMEI, si existe."""
    if not settings.traccar_admin_token:
        raise TraccarError("TRACCAR_ADMIN_TOKEN no está configurado")

    with httpx.Client(base_url=settings.traccar_base_url, timeout=5.0) as client:
        response = client.get(
            "/api/devices", params={"all": "true"}, headers=_headers()
        )
        if response.status_code >= 400:
            raise TraccarError(f"GET /api/devices → HTTP {response.status_code}")

        for dispositivo in response.json():
            if dispositivo.get("uniqueId") == imei:
                borrado = client.delete(
                    f"/api/devices/{dispositivo['id']}", headers=_headers()
                )
                if borrado.status_code >= 400 and borrado.status_code != 404:
                    raise TraccarError(
                        f"DELETE /api/devices/{dispositivo['id']} → "
                        f"HTTP {borrado.status_code}"
                    )
                logger.info("Dispositivo Traccar eliminado imei=%s", imei)
                return
