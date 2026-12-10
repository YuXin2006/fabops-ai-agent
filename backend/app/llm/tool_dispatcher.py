import json

from backend.app.llm.tools import (
    get_equipment_status,
    get_recent_alarms,
    get_sensor_data,
    get_maintenance_records,
    get_recent_lots,
    search_knowledge_base,
)


TOOL_MAP = {
    "get_equipment_status": get_equipment_status,
    "get_recent_alarms": get_recent_alarms,
    "get_sensor_data": get_sensor_data,
    "get_maintenance_records": get_maintenance_records,
    "get_recent_lots": get_recent_lots,
    "search_knowledge_base": search_knowledge_base,
}


def execute_tool(tool_call):
    name = tool_call.function.name
    arguments = json.loads(tool_call.function.arguments)

    print(f"Executing Tool: {name}")
    print("Arguments:", arguments)

    function = TOOL_MAP[name]
    result = function(**arguments)

    return result