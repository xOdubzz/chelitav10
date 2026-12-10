from datetime import datetime

from pydantic import BaseModel, Field


class UbicacionActualOut(BaseModel):
    unidad_id: int
    numero: str
    ruta_id: int
    latitud: float = Field(ge=-90, le=90)
    longitud: float = Field(ge=-180, le=180)
    velocidad_kmh: float = Field(ge=0)
    rumbo: float
    ignicion: bool
    fecha_reporte: datetime
    segundos_desde_reporte: int
