from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..auth_utils import get_current_user
from ..database import get_db
from ..models import Booking, Machine, User
from ..schemas import PaymentCreate, PaymentPixResponse
from ..services.mercadopago_service import MercadoPagoService
from ..services.schedule_service import ensure_slot_available


router = APIRouter(tags=["Pagamentos"])


@router.post("/api/pagamentos/pix", response_model=PaymentPixResponse, status_code=status.HTTP_201_CREATED)
def create_pix_payment(
    payload: PaymentCreate,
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

    service = MercadoPagoService()

    try:
        db.add(booking)
        db.flush()
        payment = service.create_pix_payment(booking, current_user)
        booking.pagamento_id = payment.get("payment_id")
        booking.qr_code = payment.get("qr_code")
        db.commit()
        db.refresh(booking)
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    return {
        "booking_id": booking.id,
        "status": booking.status,
        "payment_id": booking.pagamento_id,
        "qr_code_base64": payment.get("qr_code_base64", ""),
        "qr_code": payment.get("qr_code", ""),
        "mock": bool(payment.get("mock", False)),
    }


async def _extract_payment_id(request: Request) -> str | None:
    query_payment_id = request.query_params.get("id") or request.query_params.get("data.id")
    if query_payment_id:
        return query_payment_id

    try:
        payload = await request.json()
    except Exception:
        payload = {}

    if isinstance(payload, dict):
        data = payload.get("data") or {}
        if isinstance(data, dict) and data.get("id"):
            return str(data.get("id"))
        if payload.get("id"):
            return str(payload.get("id"))
        if payload.get("resource"):
            return str(payload.get("resource")).rstrip("/").split("/")[-1]
    return None


def _update_booking_from_payment(db: Session, payment: dict) -> Booking | None:
    payment_id = str(payment.get("id"))
    external_reference = payment.get("external_reference")
    mp_status = payment.get("status")

    booking = None
    if external_reference:
        try:
            booking = db.get(Booking, int(external_reference))
        except (TypeError, ValueError):
            booking = None

    if booking is None and payment_id:
        booking = db.query(Booking).filter(Booking.pagamento_id == payment_id).first()

    if booking is None:
        return None

    if mp_status == "approved":
        booking.status = "Confirmado"
    elif mp_status in {"cancelled", "rejected", "refunded", "charged_back"}:
        booking.status = "Cancelado"

    db.commit()
    db.refresh(booking)
    return booking


@router.post("/api/webhook/mercadopago")
async def mercadopago_webhook(request: Request, db: Session = Depends(get_db)) -> dict:
    payment_id = await _extract_payment_id(request)
    if not payment_id:
        return {"ok": True, "message": "Notificação ignorada: pagamento não identificado."}

    service = MercadoPagoService()
    payment = service.get_payment(payment_id)
    if payment is None:
        return {"ok": True, "message": "Modo simulado ou pagamento não encontrado.", "payment_id": payment_id}

    booking = _update_booking_from_payment(db, payment)
    return {
        "ok": True,
        "payment_id": payment_id,
        "status": payment.get("status"),
        "booking_id": booking.id if booking else None,
    }


@router.get("/api/webhook/mercadopago")
async def mercadopago_webhook_get(request: Request, db: Session = Depends(get_db)) -> dict:
    return await mercadopago_webhook(request, db)
