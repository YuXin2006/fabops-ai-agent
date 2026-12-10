import json
from typing import Any

from backend.app.agent.state import update_fabops_state
from backend.app.llm.tool_dispatcher import TOOL_MAP
from backend.evaluation.trace_recorder import (
    record_tool_call,
    record_tool_result,
    update_trace_context,
)


def execute_tool(
    tool_call: dict[str, Any],
    trace: dict[str, Any],
) -> dict[str, Any]:
    """
    根据 LLM 返回的 tool_call 执行对应 Tool，
    同时把 Tool Call 和 Tool Result 写入 Trace。
    """

    tool_name = tool_call["function"]["name"]

    arguments = json.loads(
        tool_call["function"]["arguments"]
    )

    print(f"\n[Tool] {tool_name}")
    print(f"[Arguments] {arguments}")

    tool_call_index = record_tool_call(
        trace=trace,
        tool_name=tool_name,
        arguments=arguments,
    )

    tool_function = TOOL_MAP.get(tool_name)

    if tool_function is None:
        result = {
            "success": False,
            "error": f"Unknown tool: {tool_name}",
        }

        record_tool_result(
            trace=trace,
            tool_call_index=tool_call_index,
            result=result,
        )

        return result

    try:
        result = tool_function(**arguments)

    except Exception as exc:
        result = {
            "success": False,
            "error": str(exc),
        }

    print(f"[Tool Result] {result}")

    record_tool_result(
        trace=trace,
        tool_call_index=tool_call_index,
        result=result,
    )

    return result


def tool_node(
    state: dict[str, Any],
) -> dict[str, Any]:
    """
    Tool Node

    执行 LLM 返回的所有 Tool Calls，
    并把查询结果写入 messages、
    FabOps State 和 Evaluation Trace。
    """

    print("\n========== Tool Node ==========")

    assistant_message = state["assistant_message"]

    if not assistant_message:
        raise RuntimeError(
            "Missing assistant message."
        )

    fabops_state = state["fabops_state"]
    trace = state["trace"]

    new_messages = list(
        state["messages"]
    )

    for tool_call in assistant_message["tool_calls"]:
        result = execute_tool(
            tool_call=tool_call,
            trace=trace,
        )

        tool_name = tool_call["function"]["name"]

        update_fabops_state(
            fabops_state,
            tool_name,
            result,
        )

        new_messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": json.dumps(
                    result,
                    ensure_ascii=False,
                ),
            }
        )

    update_trace_context(
        trace,
        equipment_name=fabops_state["equipment_name"],
        alarm_code=fabops_state["alarm_code"],
        evidence={
            "equipment_status": (
                fabops_state["equipment_status"]
                is not None
            ),
            "recent_alarms": bool(
                fabops_state["recent_alarms"]
            ),
            "sensor_data": bool(
                fabops_state["sensor_data"]
            ),
            "maintenance_records": bool(
                fabops_state["maintenance_records"]
            ),
            "recent_lots": bool(
                fabops_state["recent_lots"]
            ),
        },
    )

    return {
        "messages": new_messages,
        "fabops_state": fabops_state,
        "trace": trace,
    }