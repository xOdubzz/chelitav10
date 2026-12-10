import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_role
from app.db.session import get_db
from app.models.ruta import Ruta
from app.models.ubicacion import Ubicacion
from app.models.unidad import Unidad
from app.models.usuario import Usuario
from app.schemas.ubicaciones import UbicacionActualOut
from app.schemas.unidades import UnidadCreate, UnidadOut, UnidadUpdate
from app.services.traccar import (
    TraccarError,
    eliminar_dispositivo,
    sincronizar_dispositivo,
)
from app.services.ubicaciones import ubicaciones_actuales

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/unidades", tags=["unidades"])

# IMPORTANTE: la ruta estática se declara antes que /unidades/{unidad_id}.
@router.get("/ubicaciones-actuales", response_model=list[UbicacionActualOut])
def consultar_ubicaciones_actuales(
    ruta_id: Annotated[int | None, Query(description="Filtro opcional solo para superadmin")] = None,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    return ubicaciones_actuales(db, usuario, ruta_id)


@router.post("", response_model=UnidadOut, status_code=status.HTTP_201_CREATED)
def crear_unidad(
    payload: UnidadCreate,
    db: Session = Depends(get_db),
    _admin=Depends(require_role("superadmin")),
):
    if db.get(Ruta, payload.ruta_id) is None:
        raise HTTPException(status_code=422, detail="La ruta indicada no existe")
    if db.scalar(select(Unidad).where(Unidad.imei == payload.imei)):
        raise HTTPException(status_code=409, detail="Ya existe una unidad con ese IMEI")

    unidad = Unidad(
        numero=payload.numero,
        imei=payload.imei,
        ruta_id=payload.ruta_id,
        activa=payload.activa,
    )
    db.add(unidad)
    db.commit()
    db.refresh(unidad)

    # La unidad queda registrada aunque Traccar no esté disponible; se puede reintentar.
    try:
        sincronizar_dispositivo(unidad.imei, unidad.numero)
    except TraccarError as exc:
        logger.warning("No se pudo crear el dispositivo en Traccar: %s", exc)

    return unidad


@router.get("", response_model=list[UnidadOut])
def listar_unidades(
    db: Session = Depends(get_db),
    _admin=Depends(require_role("superadmin")),
):
    return db.scalars(select(Unidad).order_by(Unidad.numero)).all()


@router.get("/{unidad_id}", response_model=UnidadOut)
def obtener_unidad(
    unidad_id: int,
    db: Session = Depends(get_db),
    _admin=Depends(require_role("superadmin")),
):
    unidad = db.get(Unidad, unidad_id)
    if unidad is None:
        raise HTTPException(status_code=404, detail="Unidad no encontrada")
    return unidad


@router.patch("/{unidad_id}", response_model=UnidadOut)
def actualizar_unidad(
    unidad_id: int,
    payload: UnidadUpdate,
    db: Session = Depends(get_db),
    _admin=Depends(require_role("superadmin")),
):
    unidad = db.get(Unidad, unidad_id)
    if unidad is None:
        raise HTTPException(status_code=404, detail="Unidad no encontrada")
    if payload.ruta_id is not None:
        if db.get(Ruta, payload.ruta_id) is None:
            raise HTTPException(status_code=422, detail="La ruta indicada no existe")
        unidad.ruta_id = payload.ruta_id
    if payload.numero is not None:
        unidad.numero = payload.numero
    if payload.activa is not None:
        unidad.activa = payload.activa
    db.commit()
    db.refresh(unidad)
    return unidad


@router.delete("/{unidad_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_unidad(
    unidad_id: int,
    db: Session = Depends(get_db),
    _admin=Depends(require_role("superadmin")),
):
    unidad = db.get(Unidad, unidad_id)
    if unidad is None:
        raise HTTPException(status_code=404, detail="Unidad no encontrada")

    # Se intenta retirar de Traccar, pero un fallo allí no impide borrar la unidad.
    try:
        eliminar_dispositivo(unidad.imei)
    except TraccarError as exc:
        logger.warning("No se pudo eliminar el dispositivo en Traccar: %s", exc)

    # Las ubicaciones son historial de la unidad; se eliminan junto con ella.
    db.execute(delete(Ubicacion).where(Ubicacion.unidad_id == unidad.id))
    db.delete(unidad)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{unidad_id}/sync-traccar", response_model=dict[str, bool])
def sincronizar_unidad_traccar(
    unidad_id: int,
    db: Session = Depends(get_db),
    _admin=Depends(require_role("superadmin")),
):
    unidad = db.get(Unidad, unidad_id)
    if unidad is None:
        raise HTTPException(status_code=404, detail="Unidad no encontrada")
    try:
        sincronizar_dispositivo(unidad.imei, unidad.numero)
    except TraccarError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"ok": True}
