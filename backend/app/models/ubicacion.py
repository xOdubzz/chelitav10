from datetime import datetime
from typing import TYPE_CHECKING

from geoalchemy2 import Geometry
from sqlalchemy import BigInteger, Boolean, DateTime, Float, ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.unidad import Unidad


class Ubicacion(Base):
    __tablename__ = "ubicaciones"
    __table_args__ = (
        Index("ix_ubicaciones_unidad_fecha", "unidad_id", "fecha_reporte"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    unidad_id: Mapped[int] = mapped_column(
        ForeignKey("unidades.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    geom: Mapped[bytes] = mapped_column(Geometry(geometry_type="POINT", srid=4326), nullable=False)
    velocidad: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    rumbo: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    ignicion: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    fecha_reporte: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    # id de la posición en Traccar: permite deduplicar reintentos del forwarding.
    traccar_position_id: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True, unique=True, index=True
    )

    unidad: Mapped["Unidad"] = relationship(back_populates="ubicaciones")

    def __repr__(self) -> str:
        return f"<Ubicacion {self.id}: unidad={self.unidad_id}>"
