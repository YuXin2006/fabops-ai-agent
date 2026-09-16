import logging
from fastapi import APIRouter
from sqlalchemy import select

from backend.app.database import SessionLocal
from backend.app.models import Lot
from backend.app.schemas import LotResponse

logger=logging.getLogger(__name__)

router = APIRouter(
    prefix="/lots",
    tags=["Lot"],
)


@router.get(
    "/{equipment_id}",
    response_model=list[LotResponse],
)
def get_lots(
    equipment_id: int,
) -> list[Lot]:
    logger.info(
        "Querying lots for equipment: %s",
        equipment_id,
    )
    db = SessionLocal()

    try:
        result = db.execute(
            select(Lot)
            .where(Lot.equipment_id == equipment_id)
            .order_by(Lot.timestamp.desc())
        )

        return list(result.scalars().all())

    finally:
        db.close()