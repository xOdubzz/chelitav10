from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.ruta import Ruta

ROLES = ("superadmin", "checador")


class Usuario(Base):
    __tablename__ = "usuarios"
    __table_args__ = (
        CheckConstraint(
            "ruta_id IS NOT NULL OR rol <> 'checador'",
            name="ck_usuario_ruta_checador",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    rol: Mapped[str] = mapped_column(String(20), nullable=False, default="checador")
    ruta_id: Mapped[int | None] = mapped_column(
        ForeignKey("rutas.id", ondelete="RESTRICT"), nullable=True
    )

    ruta: Mapped["Ruta | None"] = relationship(back_populates="usuarios")

    def __repr__(self) -> str:
        return f"<Usuario {self.id}: {self.email}>"
