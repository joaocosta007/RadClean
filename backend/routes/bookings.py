from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..auth_utils import get_current_user
from ..database import get_db
from ..models import Booking, Machine, User
from ..schemas import BookingCreate, BookingOut
from ..services.schedule_service import ensure_slot_available, slot_label


router = APIRouter(tags=["Agendamentos"])


def serialize_booking(booking: Booking) -> dict:
    return {
        "id": booking.id,
        "maquina_id": booking.maquina_id,
        "maquina_nome": booking.maquina.nome,
        "data": booking.data,
        "horario": slot_label(booking.horario),
        "valor": booking.valor,
        "status": booking.status,
        "pagamento_id": booking.pagamento_id,
        "criado_em": booking.criado_em,
    }


@router.post("/api/agendamentos", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: BookingCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    machine = db.get(Machine, payload.maquina_id)
    if machine is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Máquina não encontrada.")

    slot_time = ensure_slot_available(db, machine.id, payload.data, payload.horario)
    booking = Booking(
        usuario_id=current_user.id,
        maquina_id=machine.id,
        data=payload.data,
        horario=slot_time,
        valor=8.0,
        status="Pendente",
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return serialize_booking(booking)


@router.get("/api/agendamentos", response_model=list[BookingOut])
def list_my_bookings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    bookings = (
        db.query(Booking)
        .filter(Booking.usuario_id == current_user.id)
        .order_by(Booking.data.desc(), Booking.horario.desc())
        .all()
    )
    return [serialize_booking(booking) for booking in bookings]


@router.patch("/api/agendamentos/{booking_id}/cancelar", response_model=BookingOut)
def cancel_booking(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    booking = db.get(Booking, booking_id)
    if booking is None or booking.usuario_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agendamento não encontrado.")
    if booking.status == "Confirmado":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Agendamentos confirmados não podem ser cancelados por aqui.")

    booking.status = "Cancelado"
    db.commit()
    db.refresh(booking)
    return serialize_booking(booking)
