from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.ruta import Ruta
    from app.models.ubicacion import Ubicacion


class Unidad(Base):
    __tablename__ = "unidades"

    id: Mapped[int] = mapped_column(primary_key=True)
    numero: Mapped[str] = mapped_column(String(80), nullable=False)
    imei: Mapped[str] = mapped_column(String(15), nullable=False, unique=True, index=True)
    ruta_id: Mapped[int] = mapped_column(
        ForeignKey("rutas.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    activa: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    ruta: Mapped["Ruta"] = relationship(back_populates="unidades")
    ubicaciones: Mapped[list["Ubicacion"]] = relationship(back_populates="unidad")

    def __repr__(self) -> str:
        return f"<Unidad {self.id}: {self.numero} ({self.imei})>"
