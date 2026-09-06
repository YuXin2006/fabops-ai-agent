from fastapi import FastAPI, HTTPException
from sqlalchemy import select

from backend.app.database import SessionLocal
from backend.app.models import (
    Alarm,
    Equipment,
    Lot,
    Maintenance,
    SensorData,
)
from backend.app.schemas import (
    AlarmResponse,
    EquipmentResponse,
    LotResponse,
    MaintenanceResponse,
    SensorDataResponse,
)


app = FastAPI(
    title="FabOps AI Agent",
    description="MES API for Fab equipment data",
    version="0.1.0",
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/equipment", response_model=list[EquipmentResponse])
def get_equipment() -> list[Equipment]:
    db = SessionLocal()

    try:
        result = db.execute(
            select(Equipment).order_by(Equipment.id)
        )

        return list(result.scalars().all())

    finally:
        db.close()


@app.get(
    "/equipment/{equipment_id}",
    response_model=EquipmentResponse,
)
def get_equipment_by_id(equipment_id: int) -> Equipment:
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


@app.get(
    "/alarms/{equipment_id}",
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


@app.get(
    "/sensor-data/{equipment_id}",
    response_model=list[SensorDataResponse],
)
def get_sensor_data(equipment_id: int) -> list[SensorData]:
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


@app.get(
    "/maintenance/{equipment_id}",
    response_model=list[MaintenanceResponse],
)
def get_maintenance_records(
    equipment_id: int,
) -> list[Maintenance]:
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


@app.get(
    "/lots/{equipment_id}",
    response_model=list[LotResponse],
)
def get_lots(equipment_id: int) -> list[Lot]:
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