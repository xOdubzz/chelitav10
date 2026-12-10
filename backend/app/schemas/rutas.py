from pydantic import BaseModel, ConfigDict, Field, model_validator


class RutaCreate(BaseModel):
    nombre: str = Field(min_length=1, max_length=120)


class RutaUpdate(BaseModel):
    nombre: str = Field(min_length=1, max_length=120)


class RutaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
