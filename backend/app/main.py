from fastapi import FastAPI
from sqlalchemy import select

from backend.app.database import SessionLocal
from backend.app.models import Equipment

app = FastAPI(
    title="FabOps AI Agent",
    description="MES API for Fab equipment data",
    version="0.1.0",
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/equipment")
def get_equipment() -> list[dict]:
    db = SessionLocal()

    try:
        result = db.execute(
            select(Equipment).order_by(Equipment.id)
        )

        equipment_list = result.scalars().all()

        return [
            {
                "id": equipment.id,
                "name": equipment.name,
                "type": equipment.type,
                "status": equipment.status,
                "location": equipment.location,
            }
            for equipment in equipment_list
        ]

    finally:
        db.close()