import logging
from datetime import datetime, timedelta, timezone
from hmac import compare_digest

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.models.ubicacion import Ubicacion
from app.models.unidad import Unidad
from app.schemas.traccar import TraccarPositionIn, TraccarWebhookIn

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

# Traccar expone Position.speed en nudos ("value in knots" en Position.java).
# La BD y la API trabajan en km/h, así que se convierte al ingerir.
NUDOS_A_KMH = 1.852


def _parse_fecha(position: TraccarPositionIn) -> datetime | None:
    """Extrae la fecha del reporte. Devuelve None si falta o es inválida."""
    for value in (position.fixTime, position.deviceTime, position.serverTime):
        if not value:
            continue
        try:
            fecha = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            continue
        if fecha.tzinfo is None:
            fecha = fecha.replace(tzinfo=timezone.utc)
        return fecha.astimezone(timezone.utc)
    return None


def _fecha_valida(fecha: datetime) -> bool:
    """Rechaza fechas imposibles o fuera de ventana para evitar replay/basura."""
    ahora = datetime.now(timezone.utc)
    return (
        fecha <= ahora + timedelta(seconds=settings.webhook_max_future_seconds)
        and fecha >= ahora - timedelta(hours=settings.webhook_max_past_hours)
    )


def _parse_ignicion(valor: object) -> bool:
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, (int, float)):
        return bool(valor)
    if isinstance(valor, str):
        return valor.strip().lower() in {"true", "1", "yes", "on"}
    return False


@router.post("/traccar", status_code=status.HTTP_204_NO_CONTENT)
def recibir_posicion(
    payload: TraccarWebhookIn,
    x_traccar_secret: str | None = Header(default=None, alias="X-Traccar-Secret"),
    db: Session = Depends(get_db),
):
    secreto = (settings.traccar_shared_secret or "").encode("utf-8")
    recibido = (x_traccar_secret or "").encode("utf-8")
    # compare_digest también sobre longitudes distintas evita diferencias de tiempo.
    if not secreto or not x_traccar_secret or not compare_digest(recibido, secreto):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="No autorizado"
        )

    position = payload.position
    unidad = db.scalar(
        select(Unidad).where(
            Unidad.imei == payload.device.uniqueId, Unidad.activa.is_(True)
        )
    )
    if unidad is None:
        # Respuesta uniforme para no permitir enumeración de IMEIs.
        logger.warning("Webhook Traccar rechazado por dispositivo no registrado")
        return None

    fecha_reporte = _parse_fecha(position)
    if fecha_reporte is None or not _fecha_valida(fecha_reporte):
        logger.warning(
            "Posición descartada por fecha ausente/fuera de ventana position_id=%s",
            position.id,
        )
        return None

    posicion_id = position.id
    if posicion_id is not None:
        ya_guardada = db.scalar(
            select(Ubicacion.id).where(Ubicacion.traccar_position_id == posicion_id)
        )
        if ya_guardada is not None:
            return None

    velocidad = max(0.0, float(position.speed or 0.0) * NUDOS_A_KMH)
    rumbo = float(position.course or 0.0) % 360
    ignicion = _parse_ignicion(position.attributes.get("ignition", False))

    ubicacion = Ubicacion(
        unidad_id=unidad.id,
        geom=func.ST_SetSRID(
            func.ST_MakePoint(position.longitude, position.latitude), 4326
        ),
        velocidad=velocidad,
        rumbo=rumbo,
        ignicion=ignicion,
        fecha_reporte=fecha_reporte,
        traccar_position_id=posicion_id,
    )
    db.add(ubicacion)
    try:
        db.commit()
    except IntegrityError:
        # Carrera entre dos reintentos con el mismo position.id.
        db.rollback()
        logger.info("Posición duplicada descartada position_id=%s", posicion_id)
    return None
