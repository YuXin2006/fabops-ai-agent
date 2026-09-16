import logging
from fastapi import APIRouter
from sqlalchemy import select

from backend.app.database import SessionLocal
from backend.app.models import Maintenance
from backend.app.schemas import MaintenanceResponse

logger=logging.getLogger(__name__)

router = APIRouter(
    prefix="/maintenance",
    tags=["Maintenance"],
)


@router.get(
    "/{equipment_id}",
    response_model=list[MaintenanceResponse],
)
def get_maintenance_records(
    equipment_id: int,
) -> list[Maintenance]:
    logger.info(
        "Querying maintenance records for equipment: %s",
        equipment_id,
    )
    db = SessionLocal()

    try:
        result = db.execute(
            select(Maintenance)
            .where(Maintenance.equipment_id == equipment_id)
            .order_by(Maintenance.timestamp.desc())
        )

        return list(result.scalars().all())

    finally:
        db.close()