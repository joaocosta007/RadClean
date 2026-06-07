from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=255)
    senha: str = Field(min_length=6, max_length=128)


class UserLogin(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    senha: str = Field(min_length=6, max_length=128)


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    email: str
    criado_em: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic


class MachineOut(BaseModel):
    id: int
    nome: str
    tipo: str
    available_slots: int
    full: bool


class ScheduleSlot(BaseModel):
    time: str
    available: bool
    reason: str | None = None


class ScheduleResponse(BaseModel):
    machine_id: int
    data: date
    manha: list[ScheduleSlot]
    tarde: list[ScheduleSlot]


class BookingCreate(BaseModel):
    maquina_id: int
    data: date
    horario: str = Field(pattern=r"^\d{2}:\d{2}$")


class PaymentCreate(BaseModel):
    maquina_id: int
    data: date
    horario: str = Field(pattern=r"^\d{2}:\d{2}$")


class BookingOut(BaseModel):
    id: int
    maquina_id: int
    maquina_nome: str
    data: date
    horario: str
    valor: float
    status: str
    pagamento_id: str | None = None
    criado_em: datetime


class PaymentPixResponse(BaseModel):
    booking_id: int
    status: str
    payment_id: str | None
    qr_code_base64: str
    qr_code: str
    mock: bool = False
