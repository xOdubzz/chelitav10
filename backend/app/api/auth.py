import secrets
from urllib.parse import parse_qs

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token, verify_password
from app.db.session import get_db
from app.models.usuario import Usuario
from app.schemas.auth import LoginIn, TokenOut
from app.schemas.usuarios import UsuarioOut
from app.api.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_session_cookies(response: Response, token: str, csrf_token: str, max_age: int) -> None:
    common = dict(
        max_age=max_age,
        path="/",
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
    )
    response.set_cookie("access_token", token, httponly=True, **common)
    response.set_cookie("csrf_token", csrf_token, httponly=False, **common)


@router.post("/login", response_model=TokenOut)
async def login(request: Request, response: Response, db: Session = Depends(get_db)):
    # Acepta JSON (email/password) y también formulario OAuth2 (username/password)
    # para que el botón "Authorize" de Swagger funcione.
    content_type = (request.headers.get("content-type") or "").lower()
    if "application/json" in content_type:
        body = await request.json()
        email = str(body.get("email") or "").strip().lower()
        password = str(body.get("password") or "")
    else:
        # OAuth2 password flow envía application/x-www-form-urlencoded.
        raw = (await request.body()).decode(errors="ignore")
        parsed = {k: v[-1] for k, v in parse_qs(raw, keep_blank_values=True).items()}
        email = str(parsed.get("username") or parsed.get("email") or "").strip().lower()
        password = str(parsed.get("password") or "")

    if not email or not password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Debes enviar correo y contraseña",
        )

    user = db.scalar(select(Usuario).where(Usuario.email == email))
    if user is None or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo o contraseña incorrectos",
        )

    token, expires_in = create_access_token(
        {"sub": str(user.id), "rol": user.rol, "ruta_id": user.ruta_id}
    )
    csrf_token = secrets.token_urlsafe(32)
    _set_session_cookies(response, token, csrf_token, expires_in)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": expires_in,
        "csrf_token": csrf_token,
    }


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response):
    for name in ("access_token", "csrf_token"):
        response.delete_cookie(name, path="/")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UsuarioOut)
def me(user: Usuario = Depends(get_current_user)):
    return user
