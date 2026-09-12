import json
import os
from typing import Any, TypedDict

from dotenv import load_dotenv
from openai import OpenAI
from langgraph.graph import StateGraph, END

from backend.app.agent.state import FabOpsState
from backend.app.llm.agent_tools import TOOLS
from backend.app.llm.tools import (
    get_equipment_status,
    get_recent_alarms,
    get_sensor_data,
    get_maintenance_records,
    get_recent_lots,
)


# ============================================================
# 1. Environment
# ============================================================

load_dotenv()

api_key = os.getenv("DEEPSEEK_API_KEY")

if not api_key:
    raise RuntimeError(
        "DEEPSEEK_API_KEY is not configured."
    )


MODEL = "deepseek-ai/DeepSeek-V4-Flash"


client = OpenAI(
    api_key=api_key,
    base_url="https://api.siliconflow.cn/v1",
)


# ============================================================
# 2. Tool Map
# ============================================================

TOOL_MAP = {
    "get_equipment_status": get_equipment_status,
    "get_recent_alarms": get_recent_alarms,
    "get_sensor_data": get_sensor_data,
    "get_maintenance_records": get_maintenance_records,
    "get_recent_lots": get_recent_lots,
}


# ============================================================
# 3. LangGraph State
# ============================================================

class AgentGraphState(TypedDict):
    """
    LangGraph 在一次 Agent 执行过程中使用的 State。

    messages:
        保存 LLM 与 Tool 之间的消息历史。

    fabops_state:
        保存 FabOps Agent 的业务状态，
        例如设备、Alarm、Sensor、Maintenance、Lot 等数据。
    """

    messages: list[dict[str, Any]]
    fabops_state: FabOpsState
    assistant_message: Any


# ============================================================
# 4. Tool Execution
# ============================================================

def execute_tool(tool_call) -> dict[str, Any]:
    """
    根据 LLM 返回的 Tool Call，
    找到对应 Python Tool 并执行。
    """

    tool_name = tool_call.function.name

    arguments = json.loads(
        tool_call.function.arguments
    )

    print(f"\n[Tool] {tool_name}")
    print(f"[Arguments] {arguments}")

    tool_function = TOOL_MAP.get(tool_name)

    if tool_function is None:
        return {
            "error": f"Unknown tool: {tool_name}"
        }

    result = tool_function(**arguments)

    print(f"[Tool Result] {result}")

    return result


# ============================================================
# 5. Update FabOps State
# ============================================================

def update_fabops_state(
    state: FabOpsState,
    tool_name: str,
    result: dict[str, Any],
) -> None:

    if tool_name == "get_equipment_status":

        equipment = result.get("equipment")

        if equipment:
            state.equipment_status = equipment
            state.equipment_name = equipment.get("name")

    elif tool_name == "get_recent_alarms":

        state.recent_alarms = result.get(
            "alarms",
            [],
        )

    elif tool_name == "get_sensor_data":

        state.sensor_data = result.get(
            "sensor_data",
            [],
        )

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


# ============================================================
# 6. LLM Node
# ============================================================

def llm_node(state: AgentGraphState):
    """
    LLM Node：

    负责：
    1. 读取当前 messages
    2. 调用 LLM
    3. 判断是否需要 Tool
    4. 返回新的 assistant message
    """

    print("\n========== LLM Node ==========")

    messages = state["messages"]

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
    )

    assistant_message = response.choices[0].message

    if assistant_message.tool_calls:

        print(
            "[LLM Decision] Tool Call"
        )

        for tool_call in assistant_message.tool_calls:
            print(
                f"  -> {tool_call.function.name}"
            )

    else:

        print(
            "[LLM Decision] Final Answer"
        )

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
                for tool_call in (
                    assistant_message.tool_calls or []
                )
            ],
        }
    )

    return {
        "messages": messages,
        "assistant_message": assistant_message,
    }


# ============================================================
# 7. Tool Node
# ============================================================

def tool_node(state: AgentGraphState):
    """
    Tool Node：

    负责执行 LLM 请求的 Tools。
    """

    print("\n========== Tool Node ==========")

    messages = state["messages"]

    assistant_message = state[
        "assistant_message"
    ]

    fabops_state = state[
        "fabops_state"
    ]

    for tool_call in assistant_message.tool_calls:

        result = execute_tool(tool_call)

        update_fabops_state(
            fabops_state,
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

    return {
        "messages": messages,
        "fabops_state": fabops_state,
    }


# ============================================================
# 8. Conditional Routing
# ============================================================

def route_after_llm(
    state: AgentGraphState,
):
    """
    决定 LLM 下一步去哪。

    有 Tool Call：
        → tools

    没有 Tool Call：
        → END
    """

    assistant_message = state[
        "assistant_message"
    ]

    if assistant_message.tool_calls:

        return "tools"

    return END


# ============================================================
# 9. Build Graph
# ============================================================

def build_graph():

    graph = StateGraph(
        AgentGraphState
    )

    # Add Nodes
    graph.add_node(
        "llm",
        llm_node,
    )

    graph.add_node(
        "tools",
        tool_node,
    )

    # Entry Point
    graph.set_entry_point(
        "llm"
    )

    # Conditional Routing
    graph.add_conditional_edges(
        "llm",
        route_after_llm,
    )

    # Tool → LLM
    graph.add_edge(
        "tools",
        "llm",
    )

    return graph.compile()


# ============================================================
# 10. Main
# ============================================================

def main():

    fabops_state = FabOpsState()

    initial_messages = [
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
            "content": (
                "为什么 ETCH_01 最近一直出现 E2034？"
                "帮我分析一下。"
            ),
        },
    ]

    graph = build_graph()

    initial_state = {
        "messages": initial_messages,
        "fabops_state": fabops_state,
    }

    print(
        "\n========== LangGraph Agent Start =========="
    )

    final_state = graph.invoke(
        initial_state
    )

    print(
        "\n========== Final Answer =========="
    )

    final_messages = final_state[
        "messages"
    ]

    for message in reversed(final_messages):

        if (
            message.get("role")
            == "assistant"
            and not message.get("tool_calls")
        ):
            print(message.get("content"))
            break

    print(
        "\n========== FabOps State =========="
    )

    final_fabops_state = final_state[
        "fabops_state"
    ]

    print(
        f"Equipment: "
        f"{final_fabops_state.equipment_name}"
    )

    print(
        f"Equipment Status: "
        f"{final_fabops_state.equipment_status}"
    )

    print(
        f"Recent Alarms: "
        f"{len(final_fabops_state.recent_alarms)}"
    )

    print(
        f"Sensor Data: "
        f"{len(final_fabops_state.sensor_data)}"
    )

    print(
        f"Maintenance Records: "
        f"{len(final_fabops_state.maintenance_records)}"
    )

    print(
        f"Recent Lots: "
        f"{len(final_fabops_state.recent_lots)}"
    )


if __name__ == "__main__":
    main()