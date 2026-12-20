import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, select

from backend.app.database import SessionLocal
from backend.app.models import MaintenanceWorkOrder,Maintenance
from backend.app.schemas import MaintenanceResponse

logger=logging.getLogger(__name__)

router = APIRouter(
    prefix="/maintenance",
    tags=["Maintenance"],
)


class BulkDeleteRequest(BaseModel):
    ids: list[int] = Field(default_factory=list)


def _serialize_work_order(work_order: MaintenanceWorkOrder) -> dict:
    return {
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


def _delete_work_orders(ids: list[int]) -> dict:
    """
    按 id 硬删除工单，返回实际删除与不存在的 id。

    同一事务内执行，任一 id 失败整体回滚。
    """

    if not ids:
        raise HTTPException(
            status_code=400,
            detail="ids must not be empty.",
        )

    db = SessionLocal()

    try:
        result = db.execute(
            select(MaintenanceWorkOrder).where(
                MaintenanceWorkOrder.id.in_(ids)
            )
        )

        existing = result.scalars().all()
        existing_ids = [item.id for item in existing]

        if existing_ids:
            db.execute(
                delete(MaintenanceWorkOrder).where(
                    MaintenanceWorkOrder.id.in_(existing_ids)
                )
            )

        db.commit()

        missing_ids = [
            item_id
            for item_id in ids
            if item_id not in existing_ids
        ]

        logger.info(
            "Deleted %s work order(s), missing: %s",
            len(existing_ids),
            missing_ids,
        )

        return {
            "deleted_ids": existing_ids,
            "missing_ids": missing_ids,
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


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
            _serialize_work_order(work_order)
            for work_order in work_orders
        ]

    finally:
        db.close()


@router.post("/work-orders/bulk-delete")
def bulk_delete_work_orders(
    request: BulkDeleteRequest,
) -> dict:
    logger.info(
        "Bulk deleting work orders: %s",
        request.ids,
    )

    return _delete_work_orders(request.ids)


@router.delete("/work-orders/{work_order_id}")
def delete_work_order(
    work_order_id: int,
) -> dict:
    logger.info(
        "Deleting work order: %s",
        work_order_id,
    )

    result = _delete_work_orders([work_order_id])

    if not result["deleted_ids"]:
        raise HTTPException(
            status_code=404,
            detail=f"Work order {work_order_id} not found.",
        )

    return result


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