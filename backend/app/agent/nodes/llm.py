from typing import Any

from backend.app.llm.agent_tools import TOOLS
from backend.app.llm.llm_client import (
    MODEL,
    get_client,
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