import json

from backend.app.llm.agent_tools import TOOLS
from backend.app.llm.llm_client import client
from backend.app.llm.tool_dispatcher import execute_tool


MODEL = "deepseek-ai/DeepSeek-V4-Flash"


def main() -> None:
    messages = [
        {
            "role": "system",
            "content": (
                "You are FabOps AI Agent, an assistant for semiconductor "
                "manufacturing equipment diagnosis. "
                "Use available tools to collect Fab data before making "
                "a diagnosis. "
                "Do not invent data."
            ),
        },
        {
            "role": "user",
            "content": (
                "为什么 ETCH_01 最近一直出现 E2034？"
                "请帮我分析一下。"
            ),
        },
    ]

    # ---------------------------------------------------------
    # 第一次调用 LLM：让模型决定需要哪些 Tools
    # ---------------------------------------------------------

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
    )

    assistant_message = response.choices[0].message

    print("=== First LLM Response ===")
    print("content:", assistant_message.content)

    if not assistant_message.tool_calls:
        print("\nLLM did not request any tools.")
        return

    print("\n=== Tool Calls ===")

    for tool_call in assistant_message.tool_calls:
        print(
            "Tool:",
            tool_call.function.name,
            "Arguments:",
            tool_call.function.arguments,
        )

    # ---------------------------------------------------------
    # 把 assistant 的 tool_calls 加入 conversation
    # ---------------------------------------------------------

    messages.append(
        {
            "role": "assistant",
            "content": assistant_message.content,
            "tool_calls": [
                {
                    "id": tool_call.id,
                    "type": "function",
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": tool_call.function.arguments,
                    },
                }
                for tool_call in assistant_message.tool_calls
            ],
        }
    )

    # ---------------------------------------------------------
    # 执行 Tools
    # ---------------------------------------------------------

    print("\n=== Tool Execution ===")

    for tool_call in assistant_message.tool_calls:
        result = execute_tool(tool_call)

        print("\nResult:")
        print(result)

        # Tool Result 必须加入 messages
        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(
                    result,
                    ensure_ascii=False,
                ),
            }
        )

    # ---------------------------------------------------------
    # 第二次调用 LLM：让模型根据 Tool Results 进行分析
    # ---------------------------------------------------------

    print("\n=== Second LLM Call ===")

    final_response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
    )

    final_message = final_response.choices[0].message

    print("\n=== Final Diagnosis ===")
    print(final_message.content)


if __name__ == "__main__":
    main()