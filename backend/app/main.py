import time
from collections import defaultdict, deque
from hmac import compare_digest
from threading import Lock

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import auth, rutas, unidades, usuarios, webhooks
from app.core.config import settings

app = FastAPI(
    title="API de Rastreo GPS",
    description="Módulo base de rastreo en tiempo real (Traccar + PostGIS + RBAC)",
    version="1.0.0",
)

METODOS_CON_CSRF = {"POST", "PUT", "PATCH", "DELETE"}
RUTAS_EXENTAS_DE_CSRF = ("/webhooks/", "/auth/login", "/docs", "/redoc", "/openapi.json")
MAX_BODY_WEBHOOK = 1_000_000
LIMITE_LOGIN = 30
VENTANA_LOGIN = 60.0

_intentos_login: dict[str, deque[float]] = defaultdict(deque)
_bloqueo_login = Lock()
_intentos_webhook: dict[str, deque[float]] = defaultdict(deque)
_bloqueo_webhook = Lock()


def _ip_cliente(request: Request) -> str:
    # Se confía en el host directo; detrás de un proxy real se debe configurar
    # forwarding de forma explícita en la capa de despliegue.
    return request.client.host if request.client else "desconocida"


@app.middleware("http")
async def protecciones_http(request: Request, call_next):
    if request.url.path == "/webhooks/traccar":
        longitud = request.headers.get("content-length")
        if longitud and longitud.isdigit() and int(longitud) > MAX_BODY_WEBHOOK:
            return JSONResponse(status_code=413, content={"detail": "Payload demasiado grande"})

        ip = _ip_cliente(request)
        ahora = time.monotonic()
        with _bloqueo_webhook:
            intentos = _intentos_webhook[ip]
            while intentos and ahora - intentos[0] > settings.webhook_rate_window_seconds:
                intentos.popleft()
            if len(intentos) >= settings.webhook_rate_limit:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Demasiadas solicitudes de webhook"},
                )
            intentos.append(ahora)

    if request.url.path == "/auth/login":
        ip = _ip_cliente(request)
        ahora = time.monotonic()
        with _bloqueo_login:
            intentos = _intentos_login[ip]
            while intentos and ahora - intentos[0] > VENTANA_LOGIN:
                intentos.popleft()
            if len(intentos) >= LIMITE_LOGIN:
                return JSONResponse(
                    status_code=429, content={"detail": "Demasiados intentos de login"}
                )
            intentos.append(ahora)

    # CSRF aplica a mutaciones autenticadas por cookie. Los requests con Bearer
    # no dependen de cookies para autenticarse, por lo que no son vulnerables a CSRF.
    if (
        request.method in METODOS_CON_CSRF
        and not request.url.path.startswith(RUTAS_EXENTAS_DE_CSRF)
        and not request.headers.get("authorization")
        and request.cookies.get("access_token")
    ):
        cookie = request.cookies.get("csrf_token")
        cabecera = request.headers.get("x-csrf-token")
        if not cookie or not cabecera or not compare_digest(cookie, cabecera):
            return JSONResponse(status_code=403, content={"detail": "Token CSRF inválido"})

    response = await call_next(request)

    # Cabeceras de seguridad básicas (complementan HTTPS/HSTS del reverse proxy).
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'",
    )
    if settings.cookie_secure:
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
    return response


# CORS se añade después para que sea el middleware más externo y cubra también los 403.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(rutas.router)
app.include_router(usuarios.router)
app.include_router(unidades.router)
app.include_router(webhooks.router)


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}
