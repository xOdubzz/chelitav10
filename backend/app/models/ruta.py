from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.unidad import Unidad
    from app.models.usuario import Usuario


class Ruta(Base):
    __tablename__ = "rutas"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)

    usuarios: Mapped[list["Usuario"]] = relationship(back_populates="ruta")
    unidades: Mapped[list["Unidad"]] = relationship(back_populates="ruta")

    def __repr__(self) -> str:
        return f"<Ruta {self.id}: {self.nombre}>"
