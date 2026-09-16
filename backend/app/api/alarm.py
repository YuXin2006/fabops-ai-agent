from fastapi import APIRouter
from sqlalchemy import select

from backend.app.database import SessionLocal
from backend.app.models import Alarm
from backend.app.schemas import AlarmResponse


router = APIRouter(
    prefix="/alarms",
    tags=["Alarm"],
)


@router.get(
    "/{equipment_id}",
    response_model=list[AlarmResponse],
)
def get_alarms(equipment_id: int) -> list[Alarm]:
    db = SessionLocal()

    try:
        result = db.execute(
            select(Alarm)
            .where(Alarm.equipment_id == equipment_id)
            .order_by(Alarm.timestamp.desc())
        )

        return list(result.scalars().all())

    finally:
        db.close()