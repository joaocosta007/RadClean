from __future__ import annotations

from datetime import date as Date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Machine
from ..schemas import MachineOut, ScheduleResponse
from ..services.schedule_service import available_slots_count, build_schedule


router = APIRouter(tags=["Máquinas e horários"])


@router.get("/api/maquinas", response_model=list[MachineOut])
def list_machines(data: Date | None = Query(default=None), db: Session = Depends(get_db)) -> list[dict]:
    selected_date = data or Date.today()
    machines = db.query(Machine).order_by(Machine.tipo.asc(), Machine.id.asc()).all()

    response = []
    for machine in machines:
        slots = available_slots_count(db, machine.id, selected_date)
        response.append(
            {
                "id": machine.id,
                "nome": machine.nome,
                "tipo": machine.tipo,
                "available_slots": slots,
                "full": slots == 0,
            }
        )
    return response


@router.get("/api/horarios", response_model=ScheduleResponse)
def list_schedule(maquina_id: int = Query(...), data: Date = Query(...), db: Session = Depends(get_db)) -> dict:
    machine = db.get(Machine, maquina_id)
    if machine is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Máquina não encontrada.")

    schedule = build_schedule(db, machine.id, data)
    return {"machine_id": machine.id, "data": data, **schedule}
