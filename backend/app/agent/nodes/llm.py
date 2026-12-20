from typing import Any

from backend.app.llm.agent_tools import TOOLS
from backend.app.llm.llm_client import (
    MODEL,
    get_client,
)


MAX_SEARCH_CALLS = 2


def _count_tool_calls(
    state: dict[str, Any],
    tool_name: str,
) -> int:
    """
    统计本次运行内某个 Tool 已被调用的次数。

    Trace 由 Tool Node 累加，
    这里只读取，不修改。
    """

    trace = state.get("trace") or {}

    return sum(
        1
        for tool_call in trace.get("tool_calls", [])
        if tool_call.get("name") == tool_name
    )


def llm_node(
    state: dict[str, Any],
) -> dict[str, Any]:
    """
    LLM Node

    职责：
    1. 读取 messages
    2. 决定是否需要 Tool
    3. 如果需要，生成 Tool Calls
    4. 如果不需要，进入 Diagnosis Node
    """

    print("\n========== LLM Node ==========")

    search_calls = _count_tool_calls(
        state,
        "search_knowledge_base",
    )

    if search_calls >= MAX_SEARCH_CALLS:
        print(
            "[LLM Decision] Knowledge search budget "
            f"exhausted ({search_calls}/{MAX_SEARCH_CALLS}), "
            "forcing diagnosis."
        )

        response = get_client().chat.completions.create(
            model=MODEL,
            messages=state["messages"],
            tools=TOOLS,
            tool_choice="none",
        )

    else:
        response = get_client().chat.completions.create(
            model=MODEL,
            messages=state["messages"],
            tools=TOOLS,
            tool_choice="auto",
        )

    assistant_message = response.choices[0].message

    assistant_message_dict = {
        "role": "assistant",
        "content": assistant_message.content,
        "tool_calls": [],
    }

    if assistant_message.tool_calls:
        print("[LLM Decision] Tool Call")

        assistant_message_dict["tool_calls"] = [
            {
                "id": tool_call.id,
                "type": "function",
                "function": {
                    "name": tool_call.function.name,
                    "arguments": tool_call.function.arguments,
                },
            }
            for tool_call in assistant_message.tool_calls
        ]

        for tool_call in assistant_message.tool_calls:
            print(
                f"  -> {tool_call.function.name}"
            )
    else:
        print("[LLM Decision] Ready for Diagnosis")

    new_messages = list(
        state["messages"]
    )

    new_messages.append(
        assistant_message_dict
    )

    return {
        "messages": new_messages,
        "assistant_message": assistant_message_dict,
    }