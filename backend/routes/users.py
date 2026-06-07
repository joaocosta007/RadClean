from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..auth_utils import get_current_user
from ..database import get_db
from ..models import Booking, User
from ..services.schedule_service import slot_label


router = APIRouter(tags=["Usuários"])


def initials(name: str) -> str:
    parts = [part for part in name.strip().split(" ") if part]
    if not parts:
        return "RC"
    return "".join(part[0].upper() for part in parts[:2])


@router.get("/api/usuarios/perfil")
def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    total_bookings = db.query(func.count(Booking.id)).filter(Booking.usuario_id == current_user.id).scalar() or 0
    total_spent = (
        db.query(func.coalesce(func.sum(Booking.valor), 0.0))
        .filter(Booking.usuario_id == current_user.id, Booking.status == "Confirmado")
        .scalar()
        or 0.0
    )

    return {
        "user": {
            "id": current_user.id,
            "nome": current_user.nome,
            "email": current_user.email,
            "iniciais": initials(current_user.nome),
        },
        "stats": {
            "agendamentos": int(total_bookings),
            "total_gasto": float(total_spent),
        },
    }


@router.get("/api/usuarios/historico")
def get_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict]:
    bookings = (
        db.query(Booking)
        .filter(Booking.usuario_id == current_user.id)
        .order_by(Booking.data.desc(), Booking.horario.desc(), Booking.id.desc())
        .all()
    )

    return [
        {
            "id": booking.id,
            "maquina": booking.maquina.nome,
            "data": booking.data.isoformat(),
            "horario": slot_label(booking.horario),
            "valor": booking.valor,
            "status": booking.status,
        }
        for booking in bookings
    ]
