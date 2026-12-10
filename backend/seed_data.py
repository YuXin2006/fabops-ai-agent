#模拟数据脚本
from datetime import datetime, timedelta

from sqlalchemy import select

from backend.app.database import SessionLocal
from backend.app.models import (
    Alarm,
    Equipment,
    Lot,
    Maintenance,
    SensorData,
)


def main() -> None:
    db = SessionLocal()

    try:
        # --------------------------------------------------
        # 0. Idempotency Guard
        # --------------------------------------------------
        existing_equipment = db.execute(
            select(Equipment)
            .where(Equipment.name == "ETCH_01")
        ).scalar_one_or_none()

        if existing_equipment is not None:
            print(
                "Mock Fab data already exists, "
                "skip seeding."
            )
            return

        # --------------------------------------------------
        # 1. Equipment
        # --------------------------------------------------
        equipment_list = [
            Equipment(
                name="ETCH_01",
                type="ETCH",
                status="RUNNING",
                location="FAB_A",
            ),
            Equipment(
                name="ETCH_02",
                type="ETCH",
                status="RUNNING",
                location="FAB_A",
            ),
            Equipment(
                name="CVD_01",
                type="CVD",
                status="RUNNING",
                location="FAB_B",
            ),
            Equipment(
                name="CLEAN_01",
                type="CLEAN",
                status="IDLE",
                location="FAB_A",
            ),
        ]

        db.add_all(equipment_list)
        db.flush()

        etch_01 = equipment_list[0]
        etch_02 = equipment_list[1]
        cvd_01 = equipment_list[2]

        # --------------------------------------------------
        # 2. Alarm
        # --------------------------------------------------
        now = datetime.now()

        alarm_list = [
            Alarm(
                equipment_id=etch_01.id,
                alarm_code="E2034",
                message="Chamber Pressure Abnormal",
                timestamp=now - timedelta(hours=1),
                severity="HIGH",
            ),
            Alarm(
                equipment_id=etch_01.id,
                alarm_code="E2034",
                message="Chamber Pressure Abnormal",
                timestamp=now - timedelta(hours=3),
                severity="HIGH",
            ),
            Alarm(
                equipment_id=etch_01.id,
                alarm_code="E2034",
                message="Chamber Pressure Abnormal",
                timestamp=now - timedelta(hours=5),
                severity="HIGH",
            ),
            Alarm(
                equipment_id=etch_01.id,
                alarm_code="E2034",
                message="Chamber Pressure Abnormal",
                timestamp=now - timedelta(hours=7),
                severity="HIGH",
            ),
            Alarm(
                equipment_id=etch_01.id,
                alarm_code="E2034",
                message="Chamber Pressure Abnormal",
                timestamp=now - timedelta(hours=9),
                severity="HIGH",
            ),
            Alarm(
                equipment_id=etch_01.id,
                alarm_code="E1051",
                message="RF Power Fluctuation",
                timestamp=now - timedelta(hours=6),
                severity="MEDIUM",
            ),
            Alarm(
                equipment_id=etch_02.id,
                alarm_code="E1102",
                message="Gas Flow Warning",
                timestamp=now - timedelta(hours=4),
                severity="MEDIUM",
            ),
        ]

        db.add_all(alarm_list)

        # --------------------------------------------------
        # 3. Sensor Data
        # --------------------------------------------------
        sensor_list = []

        for hours_ago in range(10, 0, -1):
            progress = 10 - hours_ago

            sensor_list.append(
                SensorData(
                    equipment_id=etch_01.id,
                    timestamp=now - timedelta(hours=hours_ago),
                    pressure=100.0 + progress * 2.5,
                    temperature=65.0 + progress * 0.3,
                    rf_power=100.0 - progress * 1.2,
                    pump_current=8.0 + progress * 0.45,
                )
            )

        # Normal equipment sensor data
        sensor_list.extend(
            [
                SensorData(
                    equipment_id=etch_02.id,
                    timestamp=now - timedelta(hours=2),
                    pressure=100.5,
                    temperature=65.2,
                    rf_power=99.0,
                    pump_current=7.8,
                ),
                SensorData(
                    equipment_id=cvd_01.id,
                    timestamp=now - timedelta(hours=2),
                    pressure=98.5,
                    temperature=72.0,
                    rf_power=101.0,
                    pump_current=7.5,
                ),
            ]
        )

        db.add_all(sensor_list)

        # --------------------------------------------------
        # 4. Maintenance
        # --------------------------------------------------
        maintenance_list = [
            Maintenance(
                equipment_id=etch_01.id,
                maintenance_type="INSPECTION",
                description="Vacuum pump inspection",
                timestamp=now - timedelta(days=90),
            ),
            Maintenance(
                equipment_id=etch_02.id,
                maintenance_type="CLEANING",
                description="Chamber cleaning",
                timestamp=now - timedelta(days=20),
            ),
            Maintenance(
                equipment_id=cvd_01.id,
                maintenance_type="INSPECTION",
                description="Gas flow controller inspection",
                timestamp=now - timedelta(days=30),
            ),
        ]

        db.add_all(maintenance_list)

        # --------------------------------------------------
        # 5. Lot
        # --------------------------------------------------
        lot_list = [
            Lot(
                equipment_id=etch_01.id,
                process="ETCH_PROCESS_A",
                cycle_time=42.5,
                status="COMPLETED",
                timestamp=now - timedelta(hours=8),
            ),
            Lot(
                equipment_id=etch_01.id,
                process="ETCH_PROCESS_A",
                cycle_time=44.2,
                status="COMPLETED",
                timestamp=now - timedelta(hours=6),
            ),
            Lot(
                equipment_id=etch_01.id,
                process="ETCH_PROCESS_A",
                cycle_time=47.8,
                status="COMPLETED",
                timestamp=now - timedelta(hours=4),
            ),
            Lot(
                equipment_id=etch_02.id,
                process="ETCH_PROCESS_A",
                cycle_time=41.8,
                status="COMPLETED",
                timestamp=now - timedelta(hours=5),
            ),
            Lot(
                equipment_id=cvd_01.id,
                process="CVD_PROCESS_A",
                cycle_time=55.2,
                status="COMPLETED",
                timestamp=now - timedelta(hours=5),
            ),
        ]

        db.add_all(lot_list)

        # --------------------------------------------------
        # Commit
        # --------------------------------------------------
        db.commit()

        print("Mock Fab data inserted successfully!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()