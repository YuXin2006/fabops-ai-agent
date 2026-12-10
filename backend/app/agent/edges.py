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