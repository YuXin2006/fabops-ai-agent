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
    function = getattr(tool_call, "function", None)

    name = getattr(function, "name", None)

    raw_arguments = getattr(function, "arguments", None)

    if not isinstance(name, str) or name.strip() == "":
        return {
            "success": False,
            "error": "Malformed tool call: missing function name.",
        }

    print(f"Executing Tool: {name}")

    if isinstance(raw_arguments, dict):
        arguments = raw_arguments

    else:
        try:
            arguments = json.loads(raw_arguments)

        except (json.JSONDecodeError, TypeError) as exc:
            print("Arguments:", raw_arguments)

            return {
                "success": False,
                "error": (
                    "Invalid tool arguments JSON: "
                    f"{exc}"
                ),
            }

    if not isinstance(arguments, dict):
        print("Arguments:", arguments)

        return {
            "success": False,
            "error": (
                "Tool arguments must be a JSON object, "
                f"got {type(arguments).__name__}."
            ),
        }

    print("Arguments:", arguments)

    tool_function = TOOL_MAP.get(name)

    if tool_function is None:
        return {
            "success": False,
            "error": f"Unknown tool: {name}",
        }

    try:
        return tool_function(**arguments)

    except Exception as exc:
        return {
            "success": False,
            "error": str(exc),
        }