from fastapi import APIRouter
from sqlalchemy import select

from backend.app.database import SessionLocal
from backend.app.models import SensorData
from backend.app.schemas import SensorDataResponse


router = APIRouter(
    prefix="/sensor-data",
    tags=["Sensor"],
)


@router.get(
    "/{equipment_id}",
    response_model=list[SensorDataResponse],
)
def get_sensor_data(
    equipment_id: int,
) -> list[SensorData]:
    db = SessionLocal()

    try:
        result = db.execute(
            select(SensorData)
            .where(SensorData.equipment_id == equipment_id)
            .order_by(SensorData.timestamp.desc())
        )

        return list(result.scalars().all())

    finally:
        db.close()