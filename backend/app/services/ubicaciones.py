"""Consulta de la última posición conocida de cada unidad."""

from datetime import datetime, timezone

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

try:  # SQLAlchemy 2.1+; en 2.0 se usa select().distinct(columna).
    from sqlalchemy.dialects.postgresql import distinct_on
except ImportError:  # pragma: no cover
    distinct_on = None

from app.models.unidad import Unidad
from app.models.usuario import Usuario
from app.models.ubicacion import Ubicacion
from app.schemas.ubicaciones import UbicacionActualOut


def _select_ultimas() -> Select:
    # PostgreSQL resuelve DISTINCT ON (unidad_id) con este ORDER BY.
    consulta = select(
        Ubicacion.unidad_id.label("unidad_id"),
        func.ST_X(Ubicacion.geom).label("longitud"),
        func.ST_Y(Ubicacion.geom).label("latitud"),
        Ubicacion.velocidad.label("velocidad"),
        Ubicacion.rumbo.label("rumbo"),
        Ubicacion.ignicion.label("ignicion"),
        Ubicacion.fecha_reporte.label("fecha_reporte"),
    ).order_by(Ubicacion.unidad_id, Ubicacion.fecha_reporte.desc())

    if distinct_on is not None and hasattr(consulta, "ext"):
        consulta = consulta.ext(distinct_on(Ubicacion.unidad_id))
    else:  # pragma: no cover - SQLAlchemy 2.0
        consulta = consulta.distinct(Ubicacion.unidad_id)

    ultimas = consulta.subquery("ultimas")
    return (
        select(
            Unidad.id.label("unidad_id"),
            Unidad.numero.label("numero"),
            Unidad.ruta_id.label("ruta_id"),
            ultimas.c.longitud,
            ultimas.c.latitud,
            ultimas.c.velocidad,
            ultimas.c.rumbo,
            ultimas.c.ignicion,
            ultimas.c.fecha_reporte,
        )
        .join(ultimas, ultimas.c.unidad_id == Unidad.id)
        .order_by(Unidad.numero)
    )


def ubicaciones_actuales(
    db: Session, usuario: Usuario, ruta_id: int | None = None
) -> list[UbicacionActualOut]:
    query = _select_ultimas().where(Unidad.activa.is_(True))

    # El aislamiento se impone aquí, nunca se confía en un parámetro del cliente.
    if usuario.rol != "superadmin":
        query = query.where(Unidad.ruta_id == usuario.ruta_id)
    elif ruta_id is not None:
        query = query.where(Unidad.ruta_id == ruta_id)

    ahora = datetime.now(timezone.utc)
    resultados = []
    for row in db.execute(query):
        fecha = row.fecha_reporte
        if fecha.tzinfo is None:
            fecha = fecha.replace(tzinfo=timezone.utc)
        segundos = max(0, int((ahora - fecha).total_seconds()))
        resultados.append(
            UbicacionActualOut(
                unidad_id=row.unidad_id,
                numero=row.numero,
                ruta_id=row.ruta_id,
                latitud=row.latitud,
                longitud=row.longitud,
                velocidad_kmh=max(0.0, float(row.velocidad or 0.0)),
                rumbo=float(row.rumbo or 0.0),
                ignicion=bool(row.ignicion),
                fecha_reporte=fecha,
                segundos_desde_reporte=segundos,
            )
        )
    return resultados
