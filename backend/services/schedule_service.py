from __future__ import annotations

from datetime import date, datetime, time

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from ..models import Booking


MORNING_SLOTS = ["08:00", "09:00", "10:00", "11:00"]
AFTERNOON_SLOTS = ["14:00", "15:00", "16:00", "17:00"]
ALL_SLOTS = MORNING_SLOTS + AFTERNOON_SLOTS
BLOCKING_STATUSES = ["Pendente", "Confirmado"]


def parse_slot(slot: str) -> time:
    try:
        return datetime.strptime(slot, "%H:%M").time()
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Horário inválido.") from exc


def slot_label(value: time) -> str:
    return value.strftime("%H:%M")


def is_past_slot(selected_date: date, slot: str) -> bool:
    now = datetime.now()
    slot_time = parse_slot(slot)
    return selected_date == now.date() and slot_time <= now.time().replace(second=0, microsecond=0)


def get_reserved_slots(db: Session, machine_id: int, selected_date: date) -> set[str]:
    bookings = (
        db.query(Booking)
        .filter(
            Booking.maquina_id == machine_id,
            Booking.data == selected_date,
            Booking.status.in_(BLOCKING_STATUSES),
        )
        .all()
    )
    return {slot_label(booking.horario) for booking in bookings}


def build_schedule(db: Session, machine_id: int, selected_date: date) -> dict[str, list[dict[str, str | bool | None]]]:
    reserved_slots = get_reserved_slots(db, machine_id, selected_date)

    def build_slot(slot: str) -> dict[str, str | bool | None]:
        if slot in reserved_slots:
            return {"time": slot, "available": False, "reason": "Reservado"}
        if is_past_slot(selected_date, slot):
            return {"time": slot, "available": False, "reason": "Horário encerrado"}
        return {"time": slot, "available": True, "reason": None}

    return {
        "manha": [build_slot(slot) for slot in MORNING_SLOTS],
        "tarde": [build_slot(slot) for slot in AFTERNOON_SLOTS],
    }


def available_slots_count(db: Session, machine_id: int, selected_date: date) -> int:
    schedule = build_schedule(db, machine_id, selected_date)
    slots = schedule["manha"] + schedule["tarde"]
    return sum(1 for slot in slots if bool(slot["available"]))


def ensure_slot_available(db: Session, machine_id: int, selected_date: date, slot: str) -> time:
    if slot not in ALL_SLOTS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Horário fora do funcionamento. Use 08:00-11:00 ou 14:00-17:00.",
        )

    if is_past_slot(selected_date, slot):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Este horário já passou.")

    if slot in get_reserved_slots(db, machine_id, selected_date):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Este horário já está reservado.")

    return parse_slot(slot)
