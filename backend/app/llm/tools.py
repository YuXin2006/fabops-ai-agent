from sqlalchemy import select

from backend.app.database import SessionLocal
from backend.app.knowledge.retriever import retrieve
from backend.app.models.alarm import Alarm
from backend.app.models.equipment import Equipment
from backend.app.models.lot import Lot
from backend.app.models.maintenance import Maintenance
from backend.app.models.sensor_data import SensorData


def get_equipment_status(equipment_name: str) -> dict:
    """
    Query the current status of a Fab equipment.
    """

    with SessionLocal() as db:
        statement = select(Equipment).where(
            Equipment.name == equipment_name
        )

        equipment = db.execute(statement).scalar_one_or_none()

        if equipment is None:
            return {
                "success": False,
                "error": f"Equipment '{equipment_name}' not found.",
            }

        return {
            "success": True,
            "equipment": {
                "id": equipment.id,
                "name": equipment.name,
                "type": equipment.type,
                "status": equipment.status,
                "location": equipment.location,
            },
        }


def get_recent_alarms(
    equipment_name: str,
    limit: int = 5,
) -> dict:
    """
    Query recent alarms for a Fab equipment.
    """

    with SessionLocal() as db:
        equipment_statement = select(Equipment).where(
            Equipment.name == equipment_name
        )

        equipment = db.execute(
            equipment_statement
        ).scalar_one_or_none()

        if equipment is None:
            return {
                "success": False,
                "error": f"Equipment '{equipment_name}' not found.",
            }

        alarm_statement = (
            select(Alarm)
            .where(Alarm.equipment_id == equipment.id)
            .order_by(Alarm.timestamp.desc())
            .limit(limit)
        )

        alarms = db.execute(
            alarm_statement
        ).scalars().all()

        return {
            "success": True,
            "equipment": equipment_name,
            "count": len(alarms),
            "alarms": [
                {
                    "id": alarm.id,
                    "alarm_code": alarm.alarm_code,
                    "message": alarm.message,
                    "timestamp": alarm.timestamp.isoformat(),
                    "severity": alarm.severity,
                }
                for alarm in alarms
            ],
        }


def get_sensor_data(
    equipment_name: str,
    limit: int = 5,
) -> dict:
    """
    Query recent sensor data for a Fab equipment.
    """

    with SessionLocal() as db:
        equipment_statement = select(Equipment).where(
            Equipment.name == equipment_name
        )

        equipment = db.execute(
            equipment_statement
        ).scalar_one_or_none()

        if equipment is None:
            return {
                "success": False,
                "error": f"Equipment '{equipment_name}' not found.",
            }

        sensor_statement = (
            select(SensorData)
            .where(SensorData.equipment_id == equipment.id)
            .order_by(SensorData.timestamp.desc())
            .limit(limit)
        )

        sensor_records = db.execute(
            sensor_statement
        ).scalars().all()

        return {
            "success": True,
            "equipment": equipment_name,
            "count": len(sensor_records),
            "sensor_data": [
                {
                    "id": record.id,
                    "timestamp": record.timestamp.isoformat(),
                    "pressure": record.pressure,
                    "temperature": record.temperature,
                    "rf_power": record.rf_power,
                    "pump_current": record.pump_current,
                }
                for record in sensor_records
            ],
        }


def get_maintenance_records(
    equipment_name: str,
    limit: int = 5,
) -> dict:
    """
    Query recent maintenance records for a Fab equipment.
    """

    with SessionLocal() as db:
        equipment_statement = select(Equipment).where(
            Equipment.name == equipment_name
        )

        equipment = db.execute(
            equipment_statement
        ).scalar_one_or_none()

        if equipment is None:
            return {
                "success": False,
                "error": f"Equipment '{equipment_name}' not found.",
            }

        maintenance_statement = (
            select(Maintenance)
            .where(Maintenance.equipment_id == equipment.id)
            .order_by(Maintenance.timestamp.desc())
            .limit(limit)
        )

        records = db.execute(
            maintenance_statement
        ).scalars().all()

        return {
            "success": True,
            "equipment": equipment_name,
            "count": len(records),
            "maintenance_records": [
                {
                    "id": record.id,
                    "maintenance_type": record.maintenance_type,
                    "description": record.description,
                    "timestamp": record.timestamp.isoformat(),
                }
                for record in records
            ],
        }


def get_recent_lots(
    equipment_name: str,
    limit: int = 5,
) -> dict:
    """
    Query recent production lots processed by a Fab equipment.
    """

    with SessionLocal() as db:
        equipment_statement = select(Equipment).where(
            Equipment.name == equipment_name
        )

        equipment = db.execute(
            equipment_statement
        ).scalar_one_or_none()

        if equipment is None:
            return {
                "success": False,
                "error": f"Equipment '{equipment_name}' not found.",
            }

        lot_statement = (
            select(Lot)
            .where(Lot.equipment_id == equipment.id)
            .order_by(Lot.timestamp.desc())
            .limit(limit)
        )

        lots = db.execute(
            lot_statement
        ).scalars().all()

        return {
            "success": True,
            "equipment": equipment_name,
            "count": len(lots),
            "lots": [
                {
                    "id": lot.id,
                    "process": lot.process,
                    "cycle_time": lot.cycle_time,
                    "status": lot.status,
                    "timestamp": lot.timestamp.isoformat(),
                }
                for lot in lots
            ],
        }


def search_knowledge_base(
    query: str,
    equipment_type: str | None = None,
    alarm_code: str | None = None,
    top_k: int = 3,
) -> dict:
    """
    Search the FabOps knowledge base for diagnosis references,
    including SOPs, maintenance guides and historical cases.
    """

    try:
        results = retrieve(
            query=query,
            top_k=top_k,
            equipment_type=equipment_type,
            alarm_code=alarm_code,
        )

    except Exception as exc:
        return {
            "success": False,
            "error": str(exc),
        }

    return {
        "success": True,
        "query": query,
        "count": len(results),
        "results": results,
    }