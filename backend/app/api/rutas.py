from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.db.session import get_db
from app.models.ruta import Ruta
from app.models.unidad import Unidad
from app.models.usuario import Usuario
from app.schemas.rutas import RutaCreate, RutaOut, RutaUpdate

router = APIRouter(prefix="/rutas", tags=["rutas"])


@router.post("", response_model=RutaOut, status_code=status.HTTP_201_CREATED)
def crear_ruta(
    payload: RutaCreate,
    db: Session = Depends(get_db),
    _admin=Depends(require_role("superadmin")),
):
    nombre = payload.nombre.strip()
    if db.scalar(select(Ruta).where(Ruta.nombre == nombre)):
        raise HTTPException(status_code=409, detail="Ya existe una ruta con ese nombre")
    ruta = Ruta(nombre=nombre)
    db.add(ruta)
    db.commit()
    db.refresh(ruta)
    return ruta


@router.get("", response_model=list[RutaOut])
def listar_rutas(
    db: Session = Depends(get_db),
    _admin=Depends(require_role("superadmin")),
):
    return db.scalars(select(Ruta).order_by(Ruta.nombre)).all()


@router.get("/{ruta_id}", response_model=RutaOut)
def obtener_ruta(
    ruta_id: int,
    db: Session = Depends(get_db),
    _admin=Depends(require_role("superadmin")),
):
    ruta = db.get(Ruta, ruta_id)
    if ruta is None:
        raise HTTPException(status_code=404, detail="Ruta no encontrada")
    return ruta


@router.patch("/{ruta_id}", response_model=RutaOut)
def actualizar_ruta(
    ruta_id: int,
    payload: RutaUpdate,
    db: Session = Depends(get_db),
    _admin=Depends(require_role("superadmin")),
):
    ruta = db.get(Ruta, ruta_id)
    if ruta is None:
        raise HTTPException(status_code=404, detail="Ruta no encontrada")

    nombre = payload.nombre.strip()
    duplicada = db.scalar(
        select(Ruta).where(Ruta.nombre == nombre, Ruta.id != ruta_id)
    )
    if duplicada is not None:
        raise HTTPException(status_code=409, detail="Ya existe una ruta con ese nombre")

    ruta.nombre = nombre
    db.commit()
    db.refresh(ruta)
    return ruta


@router.delete("/{ruta_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_ruta(
    ruta_id: int,
    db: Session = Depends(get_db),
    _admin=Depends(require_role("superadmin")),
):
    ruta = db.get(Ruta, ruta_id)
    if ruta is None:
        raise HTTPException(status_code=404, detail="Ruta no encontrada")

    # Las FK son RESTRICT: se valida para devolver un 409 claro en lugar de un error de BD.
    if db.scalar(select(Unidad.id).where(Unidad.ruta_id == ruta_id).limit(1)):
        raise HTTPException(
            status_code=409,
            detail="No se puede eliminar la ruta porque tiene unidades asignadas",
        )
    if db.scalar(select(Usuario.id).where(Usuario.ruta_id == ruta_id).limit(1)):
        raise HTTPException(
            status_code=409,
            detail="No se puede eliminar la ruta porque tiene usuarios asignados",
        )

    db.delete(ruta)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
