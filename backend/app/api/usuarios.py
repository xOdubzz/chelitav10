from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.core.security import hash_password
from app.db.session import get_db
from app.models.ruta import Ruta
from app.models.usuario import Usuario
from app.schemas.usuarios import UsuarioCreate, UsuarioOut, UsuarioUpdate

router = APIRouter(prefix="/usuarios", tags=["usuarios"])


@router.post("", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED)
def crear_usuario(
    payload: UsuarioCreate,
    db: Session = Depends(get_db),
    _admin=Depends(require_role("superadmin")),
):
    email = payload.email.lower()
    if db.scalar(select(Usuario).where(Usuario.email == email)):
        raise HTTPException(status_code=409, detail="Ya existe un usuario con ese correo")
    if payload.ruta_id is not None and db.get(Ruta, payload.ruta_id) is None:
        raise HTTPException(status_code=422, detail="La ruta indicada no existe")

    usuario = Usuario(
        nombre=payload.nombre,
        email=email,
        password_hash=hash_password(payload.password),
        rol=payload.rol,
        ruta_id=payload.ruta_id,
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario


@router.get("", response_model=list[UsuarioOut])
def listar_usuarios(
    db: Session = Depends(get_db),
    _admin=Depends(require_role("superadmin")),
):
    return db.scalars(select(Usuario).order_by(Usuario.email)).all()


@router.get("/{usuario_id}", response_model=UsuarioOut)
def obtener_usuario(
    usuario_id: int,
    db: Session = Depends(get_db),
    _admin=Depends(require_role("superadmin")),
):
    usuario = db.get(Usuario, usuario_id)
    if usuario is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return usuario


@router.patch("/{usuario_id}", response_model=UsuarioOut)
def actualizar_usuario(
    usuario_id: int,
    payload: UsuarioUpdate,
    db: Session = Depends(get_db),
    _admin=Depends(require_role("superadmin")),
):
    usuario = db.get(Usuario, usuario_id)
    if usuario is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    datos = payload.model_dump(exclude_unset=True)
    rol = datos.get("rol", usuario.rol)
    ruta_id = datos.get("ruta_id", usuario.ruta_id)

    if rol == "superadmin":
        ruta_id = None
    elif ruta_id is None:
        raise HTTPException(status_code=422, detail="Un checador debe tener ruta_id")
    if ruta_id is not None and db.get(Ruta, ruta_id) is None:
        raise HTTPException(status_code=422, detail="La ruta indicada no existe")

    if "email" in datos:
        email = datos["email"].lower()
        duplicado = db.scalar(
            select(Usuario).where(Usuario.email == email, Usuario.id != usuario_id)
        )
        if duplicado is not None:
            raise HTTPException(
                status_code=409, detail="Ya existe un usuario con ese correo"
            )
        usuario.email = email

    if "nombre" in datos:
        usuario.nombre = datos["nombre"]
    if "password" in datos:
        usuario.password_hash = hash_password(datos["password"])
    usuario.rol = rol
    usuario.ruta_id = ruta_id

    db.commit()
    db.refresh(usuario)
    return usuario


@router.delete("/{usuario_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_usuario(
    usuario_id: int,
    db: Session = Depends(get_db),
    admin: Usuario = Depends(require_role("superadmin")),
):
    usuario = db.get(Usuario, usuario_id)
    if usuario is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    if usuario.id == admin.id:
        raise HTTPException(
            status_code=400, detail="No puedes eliminar tu propio usuario"
        )

    db.delete(usuario)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
