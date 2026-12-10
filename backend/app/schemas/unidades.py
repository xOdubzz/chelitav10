from pydantic import BaseModel, ConfigDict, Field


class UnidadCreate(BaseModel):
    numero: str = Field(min_length=1, max_length=80)
    imei: str = Field(pattern=r"^\d{15}$")
    ruta_id: int
    activa: bool = True


class UnidadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    numero: str
    imei: str
    ruta_id: int
    activa: bool


class UnidadUpdate(BaseModel):
    activa: bool | None = None
    numero: str | None = Field(default=None, min_length=1, max_length=80)
    ruta_id: int | None = None
