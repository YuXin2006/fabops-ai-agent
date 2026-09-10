import json
import os
from openai import OpenAI
from dotenv import load_dotenv
from backend.app.llm.agent_tools import TOOLS
from backend.app.agent.state import FabOpsState
from backend.app.llm.tools import (
    get_equipment_status,
    get_recent_alarms,
    get_sensor_data,
    get_maintenance_records,
    get_recent_lots,
)

load_dotenv()


api_key = os.getenv("DEEPSEEK_API_KEY")

MODEL = "deepseek-ai/DeepSeek-V4-Flash"

client = OpenAI(
    api_key=api_key,
    base_url="https://api.siliconflow.cn/v1",
)


TOOL_MAP = {
    "get_equipment_status": get_equipment_status,
    "get_recent_alarms": get_recent_alarms,
    "get_sensor_data": get_sensor_data,
    "get_maintenance_records": get_maintenance_records,
    "get_recent_lots": get_recent_lots,
}


MAX_STEPS = 10


def execute_tool(tool_call):
    tool_name = tool_call.function.name
    arguments = json.loads(tool_call.function.arguments)

    print(f"\n[Agent] Calling Tool: {tool_name}")
    print(f"[Agent] Arguments: {arguments}")

    tool_function = TOOL_MAP.get(tool_name)

    if tool_function is None:
        return {
            "error": f"Unknown tool: {tool_name}"
        }

    result = tool_function(**arguments)

    print(f"[Tool Result] {result}")

    return result

def update_state(state: FabOpsState, tool_name: str, result: dict):
    """
    根据 Tool 类型，把 Tool Result 保存到 Agent State。
    """

    if tool_name == "get_equipment_status":
        equipment = result.get("equipment")

        if equipment:
            state.equipment_status = equipment
            state.equipment_name = equipment.get("name")

    elif tool_name == "get_recent_alarms":
        state.recent_alarms = result.get("alarms", [])

    elif tool_name == "get_sensor_data":
        state.sensor_data = result.get("sensor_data", [])

    elif tool_name == "get_maintenance_records":
        state.maintenance_records = result.get(
            "maintenance_records",
            [],
        )

    elif tool_name == "get_recent_lots":
        state.recent_lots = result.get(
            "lots",
            [],
        )

def main():
    state = FabOpsState()
    messages = [
        {
            "role": "system",
            "content": """
You are FabOps AI Agent.

You help semiconductor manufacturing engineers
diagnose equipment problems.

Use available MES tools when you need real equipment,
alarm, sensor, maintenance, or lot information.

Do not call tools unnecessarily.

After collecting enough information,
stop calling tools and provide a diagnosis.
""",
        },
        {
            "role": "user",
            "content": "为什么 ETCH_01 最近一直出现 E2034？帮我分析一下。",
        },
    ]

    for step in range(MAX_STEPS):

        print(f"\n========== Agent Step {step + 1} ==========")

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )

        assistant_message = response.choices[0].message

        # 没有 Tool Call
        # 说明 LLM 认为已经收集了足够的信息
        # 可以直接回答用户
        if not assistant_message.tool_calls:

            print("\n========== Final Answer ==========")
            print(assistant_message.content)
            state.diagnosis = {
                "content": assistant_message.content
            }

            break

        # 保存 LLM 的 Tool Call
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

        # 执行 Tool
        for tool_call in assistant_message.tool_calls:

            result = execute_tool(tool_call)
            update_state(
                state,
                tool_call.function.name,
                result,
            )

            # 把 Tool Result 返回给 LLM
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
        f"Equipment: {state.equipment_name}"
    )

    print(
        f"Equipment Status: {state.equipment_status}"
    )

    print(
        f"Recent Alarms: {len(state.recent_alarms)}"
    )

    print(
        f"Sensor Data: {len(state.sensor_data)}"
    )

    print(
        f"Maintenance Records: "
        f"{len(state.maintenance_records)}"
    )

    print(
        f"Recent Lots: {len(state.recent_lots)}"
    )
    print(
        f"Diagnosis: {state.diagnosis}"
    )

if __name__ == "__main__":
    main()