from functools import lru_cache
from urllib.parse import quote_plus

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # PostgreSQL / PostGIS
    db_user: str = "cheli"
    db_password: str = "cheli"
    db_host: str = "db"
    db_port: int = 5432
    db_name: str = "chelitapp"

    # JWT
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Webhook de Traccar
    traccar_shared_secret: str = ""
    traccar_base_url: str = "http://traccar:8082"
    traccar_admin_token: str = ""

    # Cookies de sesión
    cookie_secure: bool = False
    cookie_samesite: str = "strict"
    cors_origins: list[str] = ["http://localhost:5173"]

    # Seed inicial
    superadmin_email: str = "admin@example.com"
    superadmin_password: str = ""
    superadmin_nombre: str = "Super Admin"

    # Hardening
    webhook_max_future_seconds: int = 900      # 15 min
    webhook_max_past_hours: int = 72            # 3 días (permite buffer de dispositivos)
    webhook_rate_limit: int = 120               # requests por ventana por IP
    webhook_rate_window_seconds: float = 60.0

    @model_validator(mode="after")
    def _validar_secretos(self) -> "Settings":
        # Evita arrancar en producción con valores inseguros por defecto.
        secretos = {
            "JWT_SECRET": self.jwt_secret,
            "TRACCAR_SHARED_SECRET": self.traccar_shared_secret,
        }
        for nombre, valor in secretos.items():
            if not valor or valor.startswith("cambia-"):
                raise ValueError(f"{nombre} debe configurarse con un valor seguro")
            if len(valor) < 32:
                raise ValueError(f"{nombre} debe tener al menos 32 caracteres")
        if self.cookie_samesite.lower() not in {"strict", "lax", "none"}:
            raise ValueError("COOKIE_SAMESITE debe ser strict, lax o none")
        if self.cookie_samesite.lower() == "none" and not self.cookie_secure:
            raise ValueError("COOKIE_SECURE debe ser true cuando COOKIE_SAMESITE=none")
        return self

    @property
    def database_url(self) -> str:
        user = quote_plus(self.db_user)
        password = quote_plus(self.db_password)
        return (
            f"postgresql+psycopg://{user}:{password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
