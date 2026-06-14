from __future__ import annotations

from datetime import date, datetime, time
from typing import Optional

from sqlalchemy import Date, DateTime, Float, ForeignKey, String, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class User(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    agendamentos: Mapped[list["Booking"]] = relationship(back_populates="usuario")


class Machine(Base):
    __tablename__ = "maquinas"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    nome: Mapped[str] = mapped_column(String(80), nullable=False)
    tipo: Mapped[str] = mapped_column(String(20), nullable=False)  # lavar | secar

    agendamentos: Mapped[list["Booking"]] = relationship(back_populates="maquina")


class Booking(Base):
    __tablename__ = "agendamentos"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True, nullable=False)
    maquina_id: Mapped[int] = mapped_column(ForeignKey("maquinas.id"), index=True, nullable=False)
    data: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    horario: Mapped[time] = mapped_column(Time, nullable=False)
    valor: Mapped[float] = mapped_column(Float, default=8.0, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="Pendente", index=True, nullable=False)
    pagamento_id: Mapped[Optional[str]] = mapped_column(String(120), unique=True, nullable=True)
    qr_code: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    usuario: Mapped[User] = relationship(back_populates="agendamentos")
    maquina: Mapped[Machine] = relationship(back_populates="agendamentos")
