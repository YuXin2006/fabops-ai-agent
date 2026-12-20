from typing import Any


def route_after_llm(
    state: dict[str, Any],
) -> str:
    """
    Conditional Routing

    如果 LLM 返回 Tool Call：
        → Tool Node

    如果 LLM 不再需要 Tool：
        → Diagnosis Node
    """

    assistant_message = state[
        "assistant_message"
    ]

    if not assistant_message:
        raise RuntimeError(
            "Missing assistant message."
        )

    if assistant_message["tool_calls"]:
        return "tools"

    return "diagnosis"

def route_after_diagnosis(
    state: dict[str, Any],
) -> str:
    """
    Conditional Routing

    诊断完成后：
        工程师明确要求创建工单
            → Human Approval Node

        未要求创建工单
            → END（不挂起，不建单）
    """

    if state.get("work_order_requested"):
        return "human_approval"

    return "end"
