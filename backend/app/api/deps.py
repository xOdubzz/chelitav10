import logging
from collections.abc import Callable

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from jose import ExpiredSignatureError, JWTError
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.usuario import Usuario

logger = logging.getLogger(__name__)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)

CREDENCIALES_INVALIDAS = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Credenciales inválidas o expiradas",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(
    request: Request,
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Usuario:
    # El header Bearer tiene prioridad; si no viene se usa la cookie httpOnly.
    bearer = request.headers.get("authorization", "")
    if bearer.lower().startswith("bearer "):
        token = bearer.split(" ", 1)[1].strip()
    elif not token:
        token = request.cookies.get("access_token")

    if not token:
        raise CREDENCIALES_INVALIDAS

    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except ExpiredSignatureError:
        raise CREDENCIALES_INVALIDAS
    except JWTError:
        raise CREDENCIALES_INVALIDAS
    except (KeyError, ValueError, TypeError):
        logger.warning("Token con formato de claims inválido")
        raise CREDENCIALES_INVALIDAS

    # Se recarga desde BD para que cambios de rol/baja surtan efecto de inmediato.
    user = db.get(Usuario, user_id)
    if user is None:
        raise CREDENCIALES_INVALIDAS
    return user


def require_role(*roles: str) -> Callable[..., Usuario]:
    def dependency(user: Usuario = Depends(get_current_user)) -> Usuario:
        if user.rol not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permiso para esta operación",
            )
        return user

    return dependency
