import json

from backend.app.agent.prompts import SYSTEM_PROMPT
from backend.app.agent.state import (
    create_initial_fabops_state,
    update_fabops_state,
)
from backend.app.llm.agent_tools import TOOLS
from backend.app.llm.llm_client import (
    MODEL,
    get_client,
)
from backend.app.llm.tool_dispatcher import TOOL_MAP


MAX_STEPS = 10


def execute_tool(tool_call):
    tool_name = tool_call.function.name
    arguments = json.loads(tool_call.function.arguments)

    print(f"\n[Agent] Calling Tool: {tool_name}")
    print(f"[Agent] Arguments: {arguments}")

    tool_function = TOOL_MAP.get(tool_name)

    if tool_function is None:
        return {
            "success": False,
            "error": f"Unknown tool: {tool_name}",
        }

    result = tool_function(**arguments)

    print(f"[Tool Result] {result}")

    return result


def main():
    state = create_initial_fabops_state()

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        },
        {
            "role": "user",
            "content": "为什么 ETCH_01 最近一直出现 E2034？帮我分析一下。",
        },
    ]

    client = get_client()

    for step in range(MAX_STEPS):

        print(f"\n========== Agent Step {step + 1} ==========")

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )

        assistant_message = response.choices[0].message

        if not assistant_message.tool_calls:

            print("\n========== Final Answer ==========")
            print(assistant_message.content)
            state["diagnosis"] = {
                "content": assistant_message.content
            }

            break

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

        for tool_call in assistant_message.tool_calls:

            result = execute_tool(tool_call)
            update_fabops_state(
                state,
                tool_call.function.name,
                result,
            )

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

    else:
        print("\nAgent stopped: maximum steps reached.")

    print(
        "\n========== Agent State =========="
    )

    print(
        f"Equipment: {state['equipment_name']}"
    )

    print(
        f"Equipment Status: {state['equipment_status']}"
    )

    print(
        f"Recent Alarms: {len(state['recent_alarms'])}"
    )

    print(
        f"Sensor Data: {len(state['sensor_data'])}"
    )

    print(
        f"Maintenance Records: "
        f"{len(state['maintenance_records'])}"
    )

    print(
        f"Recent Lots: {len(state['recent_lots'])}"
    )

    print(
        f"Diagnosis: {state['diagnosis']}"
    )


if __name__ == "__main__":
    main()