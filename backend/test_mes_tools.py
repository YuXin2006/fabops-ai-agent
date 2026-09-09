from backend.app.llm.tools import (
    get_equipment_status,
    get_recent_alarms,
    get_sensor_data,
    get_maintenance_records,
    get_recent_lots,
)


def main() -> None:
    print("=== Equipment Status Tool ===")

    equipment_result = get_equipment_status("ETCH_01")
    print(equipment_result)

    print("\n=== Recent Alarms Tool ===")

    alarm_result = get_recent_alarms(
        "ETCH_01",
        limit=5,
    )
    print(alarm_result)

    print("\n=== Sensor Data Tool ===")

    sensor_result = get_sensor_data(
        "ETCH_01",
        limit=5,
    )
    print(sensor_result)

    print("\n=== Maintenance Records Tool ===")

    maintenance_result = get_maintenance_records(
        "ETCH_01",
        limit=5,
    )
    print(maintenance_result)

    print("\n=== Recent Lots Tool ===")

    lot_result = get_recent_lots(
        "ETCH_01",
        limit=5,
    )
    print(lot_result)

    print("\n=== Non-existing Equipment ===")

    missing_result = get_recent_lots(
        "ETCH_99",
        limit=5,
    )
    print(missing_result)


if __name__ == "__main__":
    main()