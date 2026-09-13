import sys
from pathlib import Path

from mcp.server import MCPServer


# mcp_server.py 位于:
# fabops-ai-agent/backend/mcp_server.py
#
# 这里显式把项目根目录加入 Python import path，
# 保证作为独立 subprocess 启动时仍然可以导入 backend 包。
PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from backend.app.llm.tools import (
    get_equipment_status as query_equipment_status,
    get_recent_alarms as query_recent_alarms,
    get_sensor_data as query_sensor_data,
    get_maintenance_records as query_maintenance_records,
    get_recent_lots as query_recent_lots,
)


mcp = MCPServer(
    "FabOps MCP Server",
    instructions=(
        "MCP server providing simulated Fab MES "
        "equipment, alarm, sensor, maintenance, "
        "and lot information."
    ),
)


@mcp.tool()
def get_equipment_status(
    equipment_name: str,
) -> dict:
    """
    Get the current status of a Fab equipment.
    """

    return query_equipment_status(
        equipment_name=equipment_name,
    )


@mcp.tool()
def get_recent_alarms(
    equipment_name: str,
    limit: int = 10,
) -> dict:
    """
    Get recent alarms for a Fab equipment.
    """

    return query_recent_alarms(
        equipment_name=equipment_name,
        limit=limit,
    )


@mcp.tool()
def get_sensor_data(
    equipment_name: str,
    limit: int = 10,
) -> dict:
    """
    Get recent sensor data for a Fab equipment.
    """

    return query_sensor_data(
        equipment_name=equipment_name,
        limit=limit,
    )


@mcp.tool()
def get_maintenance_records(
    equipment_name: str,
    limit: int = 10,
) -> dict:
    """
    Get recent maintenance records for a Fab equipment.
    """

    return query_maintenance_records(
        equipment_name=equipment_name,
        limit=limit,
    )


@mcp.tool()
def get_recent_lots(
    equipment_name: str,
    limit: int = 10,
) -> dict:
    """
    Get recent production lots for a Fab equipment.
    """

    return query_recent_lots(
        equipment_name=equipment_name,
        limit=limit,
    )


if __name__ == "__main__":
    # 本地开发阶段使用 stdio。
    #
    # MCP Client 会把这个文件作为子进程启动，
    # 并通过 stdin / stdout 与它通信。
    mcp.run(
        transport="stdio",
    )