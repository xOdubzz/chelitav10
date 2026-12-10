from functools import lru_cache
from urllib.parse import quote_plus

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
    jwt_secret: str = "cambia-este-jwt-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Webhook de Traccar
    traccar_shared_secret: str = "cambia-este-secreto"
    traccar_base_url: str = "http://traccar:8082"
    traccar_admin_token: str = ""

    # Cookies de sesión
    cookie_secure: bool = False
    cookie_samesite: str = "strict"
    cors_origins: list[str] = ["http://localhost:5173"]

    # Seed inicial
    superadmin_email: str = "admin@example.com"
    superadmin_password: str = "cambia-esta-contraseña"
    superadmin_nombre: str = "Super Admin"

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
