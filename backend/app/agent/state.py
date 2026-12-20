from typing import Any, TypedDict


class FabOpsGraphState(TypedDict):
    """
    FabOps 业务状态（可序列化）。

    只使用基础 Python 数据类型，
    保证 LangGraph Checkpoint 可以序列化。
    """

    equipment_name: str | None
    alarm_code: str | None
    question: str | None
    question_type: str | None
    policy: str | None

    equipment_status: dict[str, Any] | None
    recent_alarms: list[dict[str, Any]]
    sensor_data: list[dict[str, Any]]
    maintenance_records: list[dict[str, Any]]
    recent_lots: list[dict[str, Any]]

    retrieved_knowledge: list[dict[str, Any]]
    diagnosis: dict[str, Any] | None


class AgentGraphState(TypedDict):
    """
    LangGraph 执行状态。

    所有字段都使用可序列化的 Python 数据类型。
    """

    messages: list[dict[str, Any]]
    fabops_state: FabOpsGraphState
    assistant_message: dict[str, Any] | None
    human_approved: bool | None
    work_order_requested: bool
    trace: dict[str, Any]


def create_initial_fabops_state() -> FabOpsGraphState:
    """
    创建初始 FabOps Graph State。
    """

    return {
        "equipment_name": None,
        "alarm_code": None,
        "question": None,
        "question_type": None,
        "policy": None,
        "equipment_status": None,
        "recent_alarms": [],
        "sensor_data": [],
        "maintenance_records": [],
        "recent_lots": [],
        "retrieved_knowledge": [],
        "diagnosis": None,
    }


def update_fabops_state(
    state: FabOpsGraphState,
    tool_name: str,
    result: dict[str, Any],
) -> None:
    """
    将 Tool 查询结果保存到可序列化的 FabOpsGraphState。
    """

    if tool_name == "get_equipment_status":
        equipment = result.get("equipment")

        if equipment:
            state["equipment_status"] = equipment
            state["equipment_name"] = equipment.get("name")

    elif tool_name == "get_recent_alarms":
        state["recent_alarms"] = result.get(
            "alarms",
            [],
        )

    elif tool_name == "get_sensor_data":
        state["sensor_data"] = result.get(
            "sensor_data",
            [],
        )

    elif tool_name == "get_maintenance_records":
        state["maintenance_records"] = result.get(
            "maintenance_records",
            [],
        )

    elif tool_name == "get_recent_lots":
        state["recent_lots"] = result.get(
            "lots",
            [],
        )

    elif tool_name == "search_knowledge_base":
        state["retrieved_knowledge"] = result.get(
            "results",
            [],
        )