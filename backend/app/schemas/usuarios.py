from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class UsuarioCreate(BaseModel):
    nombre: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    rol: Literal["superadmin", "checador"] = "checador"
    ruta_id: int | None = None

    @model_validator(mode="after")
    def validar_ruta_por_rol(self) -> "UsuarioCreate":
        if self.rol == "checador" and self.ruta_id is None:
            raise ValueError("Un checador debe tener ruta_id")
        if self.rol == "superadmin" and self.ruta_id is not None:
            raise ValueError("Un superadmin no debe tener ruta_id")
        return self


class UsuarioUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
    rol: Literal["superadmin", "checador"] | None = None
    ruta_id: int | None = None


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    email: EmailStr
    rol: str
    ruta_id: int | None
