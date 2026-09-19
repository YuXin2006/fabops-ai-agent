from typing import Any, TypedDict


class ToolCallTrace(TypedDict):
    name: str
    arguments: dict[str, Any]
    result: Any
    success: bool


class AgentTrace(TypedDict):
    case_id: str
    question: str
    equipment_name: str | None
    alarm_code: str | None

    tool_calls: list[ToolCallTrace]

    evidence: dict[str, Any]

    diagnosis: str | None

    human_approved: bool | None