import logging
from fastapi import APIRouter
from sqlalchemy import select

from backend.app.database import SessionLocal
from backend.app.models import MaintenanceWorkOrder,Maintenance
from backend.app.schemas import MaintenanceResponse

logger=logging.getLogger(__name__)

router = APIRouter(
    prefix="/maintenance",
    tags=["Maintenance"],
)


@router.get("/work-orders")
def get_work_orders() -> list[dict]:
    logger.info("Querying maintenance work orders")

    db = SessionLocal()

    try:
        result = db.execute(
            select(MaintenanceWorkOrder)
            .order_by(MaintenanceWorkOrder.created_at.desc())
        )

        work_orders = result.scalars().all()

        return [
            {
                "id": work_order.id,
                "work_order_no": work_order.work_order_no,
                "equipment_id": work_order.equipment_id,
                "alarm_code": work_order.alarm_code,
                "maintenance_type": work_order.maintenance_type,
                "description": work_order.description,
                "priority": work_order.priority,
                "status": work_order.status,
                "created_at": work_order.created_at,
            }
            for work_order in work_orders
        ]

    finally:
        db.close()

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