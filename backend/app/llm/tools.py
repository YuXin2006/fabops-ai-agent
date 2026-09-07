from backend.app.database import SessionLocal
from backend.app.models import Equipment


def get_equipment_status(equipment_name: str) -> dict:
    db = SessionLocal()

    try:
        equipment = (
            db.query(Equipment)
            .filter(Equipment.name == equipment_name)
            .first()
        )

        if equipment is None:
            return {
                "found": False,
                "equipment_name": equipment_name,
            }

        return {
            "found": True,
            "equipment_name": equipment.name,
            "equipment_type": equipment.type,
            "status": equipment.status,
            "location": equipment.location,
        }

    finally:
        db.close()