from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from backend.app.database import SessionLocal
from backend.app.models import Equipment
from backend.app.schemas import EquipmentResponse


router = APIRouter(
    prefix="/equipment",
    tags=["Equipment"],
)


@router.get(
    "",
    response_model=list[EquipmentResponse],
)
def get_equipment() -> list[Equipment]:
    db = SessionLocal()

    try:
        result = db.execute(
            select(Equipment).order_by(Equipment.id)
        )

        return list(result.scalars().all())

    finally:
        db.close()


@router.get(
    "/{equipment_id}",
    response_model=EquipmentResponse,
)
def get_equipment_by_id(
    equipment_id: int,
) -> Equipment:
    db = SessionLocal()

    try:
        equipment = db.get(Equipment, equipment_id)

        if equipment is None:
            raise HTTPException(
                status_code=404,
                detail=f"Equipment {equipment_id} not found",
            )

        return equipment

    finally:
        db.close()
        
        
        
        
        
        
        
        