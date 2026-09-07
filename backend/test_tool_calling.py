import json

from backend.app.llm.llm_client import client
from backend.app.llm.tools import get_equipment_status


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_equipment_status",
            "description": "查询 Fab 设备当前状态。",
            "parameters": {
                "type": "object",
                "properties": {
                    "equipment_name": {
                        "type": "string",
                        "description": "设备名称，例如 ETCH_01",
                    }
                },
                "required": ["equipment_name"],
            },
        },
    }
]


def main() -> None:
    messages = [
        {
            "role": "user",
            "content": "请帮我查询 ETCH_01 当前的设备状态。",
        }
    ]

    # =========================
    # 1. 第一次调用 LLM
    # =========================
    response = client.chat.completions.create(
        model="deepseek-ai/DeepSeek-V4-Flash",
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
    )

    message = response.choices[0].message

    print("=== First LLM Response ===")
    print(message)

    # LLM 没有调用 Tool
    if not message.tool_calls:
        print("\nLLM 没有调用任何 Tool。")
        print("Final Answer:")
        print(message.content)
        return

    # =========================
    # 2. 获取 Tool Call
    # =========================
    tool_call = message.tool_calls[0]

    tool_name = tool_call.function.name
    arguments = json.loads(tool_call.function.arguments)

    print("\n=== Tool Call ===")
    print("Tool Name:", tool_name)
    print("Arguments:", arguments)

    # =========================
    # 3. Python 执行 Tool
    # =========================
    if tool_name == "get_equipment_status":
        tool_result = get_equipment_status(
            arguments["equipment_name"]
        )
    else:
        raise ValueError(f"Unknown tool: {tool_name}")

    print("\n=== Tool Result ===")
    print(tool_result)

    # =========================
    # 4. 把 LLM 的 Tool Call
    #    加入 conversation
    # =========================
    messages.append(
        {
            "role": "assistant",
            "content": message.content,
            "tool_calls": [
                {
                    "id": tool_call.id,
                    "type": "function",
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": tool_call.function.arguments,
                    },
                }
            ],
        }
    )

    # =========================
    # 5. 把 Tool Result
    #    返回给 LLM
    # =========================
    messages.append(
        {
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": json.dumps(
                tool_result,
                ensure_ascii=False,
            ),
        }
    )

    # =========================
    # 6. 第二次调用 LLM
    # =========================
    final_response = client.chat.completions.create(
        model="deepseek-ai/DeepSeek-V4-Flash",
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
    )

    final_message = final_response.choices[0].message

    print("\n=== Final LLM Response ===")
    print(final_message.content)


if __name__ == "__main__":
    main()