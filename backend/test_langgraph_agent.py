import json
import os
from typing import Any, TypedDict

from dotenv import load_dotenv
from openai import OpenAI
from langgraph.graph import END, StateGraph

from backend.app.agent.state import FabOpsState
from backend.app.llm.agent_tools import TOOLS
from backend.app.llm.tools import (
    get_equipment_status,
    get_recent_alarms,
    get_sensor_data,
    get_maintenance_records,
    get_recent_lots,
)


load_dotenv()


API_KEY = os.getenv("DEEPSEEK_API_KEY")

if not API_KEY:
    raise RuntimeError(
        "DEEPSEEK_API_KEY is not configured."
    )


MODEL = "deepseek-ai/DeepSeek-V4-Flash"


client = OpenAI(
    api_key=API_KEY,
    base_url="https://api.siliconflow.cn/v1",
)


class AgentGraphState(TypedDict):
    """
    LangGraph execution state.

    messages:
        保存 LLM / Tool Calling 消息。

    fabops_state:
        保存 FabOps 业务状态。

    assistant_message:
        保存最近一次 LLM 返回的消息。
    """

    messages: list[dict[str, Any]]
    fabops_state: FabOpsState
    assistant_message: Any
    human_approved:bool | None


TOOL_MAP = {
    "get_equipment_status": get_equipment_status,
    "get_recent_alarms": get_recent_alarms,
    "get_sensor_data": get_sensor_data,
    "get_maintenance_records": get_maintenance_records,
    "get_recent_lots": get_recent_lots,
}


def execute_tool(tool_call) -> dict[str, Any]:
    """
    根据 LLM 返回的 tool_call 执行对应 Tool。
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
            "success": False,
            "error": f"Unknown tool: {tool_name}",
        }

    result = tool_function(**arguments)

    print(f"[Tool Result] {result}")

    return result


def update_fabops_state(
    state: FabOpsState,
    tool_name: str,
    result: dict[str, Any],
) -> None:
    """
    将 Tool 查询结果保存到 FabOpsState。
    """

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


def llm_node(
    state: AgentGraphState,
) -> dict[str, Any]:
    """
    LLM Node

    职责：
    1. 读取当前 messages
    2. 决定是否需要调用 Tool
    3. 如果需要，则生成 Tool Calls
    4. 如果不需要，则交给 Diagnosis Node
    """

    print("\n========== LLM Node ==========")

    response = client.chat.completions.create(
        model=MODEL,
        messages=state["messages"],
        tools=TOOLS,
        tool_choice="auto",
    )

    assistant_message = response.choices[0].message

    if assistant_message.tool_calls:
        print("[LLM Decision] Tool Call")

        for tool_call in assistant_message.tool_calls:
            print(
                f"  -> {tool_call.function.name}"
            )
    else:
        print("[LLM Decision] Ready for Diagnosis")

    assistant_message_dict = {
        "role": "assistant",
        "content": assistant_message.content,
        "tool_calls": [],
    }

    if assistant_message.tool_calls:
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

    new_messages = list(
        state["messages"]
    )

    new_messages.append(
        assistant_message_dict
    )

    return {
        "messages": new_messages,
        "assistant_message": assistant_message,
    }


def tool_node(
    state: AgentGraphState,
) -> dict[str, Any]:
    """
    Tool Node

    执行 LLM 返回的所有 Tool Calls，
    并把查询结果写入：
    1. messages
    2. FabOpsState
    """

    print("\n========== Tool Node ==========")

    assistant_message = state["assistant_message"]
    fabops_state = state["fabops_state"]

    new_messages = list(
        state["messages"]
    )

    for tool_call in assistant_message.tool_calls:

        result = execute_tool(tool_call)

        update_fabops_state(
            fabops_state,
            tool_call.function.name,
            result,
        )

        new_messages.append(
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
        "messages": new_messages,
        "fabops_state": fabops_state,
    }


def diagnosis_node(
    state: AgentGraphState,
) -> dict[str, Any]:
    """
    Diagnosis Node

    根据已经收集到的 FabOps 数据，
    生成最终故障诊断。
    """

    print("\n========== Diagnosis Node ==========")

    fabops_state = state["fabops_state"]

    diagnosis_prompt = f"""
You are a semiconductor manufacturing equipment
failure diagnosis assistant.

Use the following FabOps data to diagnose the equipment problem.

Equipment:
{json.dumps(
    fabops_state.equipment_status,
    ensure_ascii=False,
    indent=2,
)}

Recent Alarms:
{json.dumps(
    fabops_state.recent_alarms,
    ensure_ascii=False,
    indent=2,
)}

Sensor Data:
{json.dumps(
    fabops_state.sensor_data,
    ensure_ascii=False,
    indent=2,
)}

Maintenance Records:
{json.dumps(
    fabops_state.maintenance_records,
    ensure_ascii=False,
    indent=2,
)}

Recent Lots:
{json.dumps(
    fabops_state.recent_lots,
    ensure_ascii=False,
    indent=2,
)}

Please provide:
1. Most likely root cause
2. Supporting evidence
3. Recommended actions
4. Uncertainty or missing evidence

Do not invent data that does not exist.
Clearly distinguish observed facts from diagnosis.
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a FabOps equipment "
                    "diagnosis assistant."
                ),
            },
            {
                "role": "user",
                "content": diagnosis_prompt,
            },
        ],
    )

    diagnosis_content = (
        response.choices[0].message.content
    )

    if diagnosis_content is None:
        raise RuntimeError(
            "Diagnosis Node returned empty content."
        )

    fabops_state.diagnosis = {
        "content": diagnosis_content,
    }

    print("\n========== Diagnosis Result ==========")
    print(diagnosis_content)

    return {
        "fabops_state": fabops_state,
    }


def route_after_llm(
    state: AgentGraphState,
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

    if assistant_message.tool_calls:
        return "tools"

    return "diagnosis"

def human_approval_node(
    state: AgentGraphState,
) -> dict[str, Any]:
    """
    Human-in-the-loop Node

    Agent 只负责提出建议。
    高风险动作必须由人确认。

    当前版本使用命令行模拟人工审批。
    """

    print(
        "\n========== Human Approval =========="
    )

    fabops_state = state["fabops_state"]

    diagnosis = fabops_state.diagnosis

    if not diagnosis:
        raise RuntimeError(
            "No diagnosis available for human approval."
        )

    print("\nAgent Diagnosis:")
    print(diagnosis["content"])

    print(
        "\nThe Agent has provided a diagnosis "
        "and recommended actions."
    )

    print(
        "Human approval is required before "
        "any high-risk action."
    )

    while True:
        approval = input(
            "\nApprove the Agent recommendation? [y/n]: "
        ).strip().lower()

        if approval == "y":
            human_approved = True

            print(
                "\n[Human Decision] APPROVED"
            )

            break

        if approval == "n":
            human_approved = False

            print(
                "\n[Human Decision] REJECTED"
            )

            break

        print(
            "Invalid input. Please enter y or n."
        )

    return {
        "human_approved": human_approved,
        "fabops_state": fabops_state,
    }



def build_graph():
    """
    构建 LangGraph Workflow。

    Workflow:

        LLM
         ↓
       Tools
         ↓
         LLM
       /   \
    Tools  Diagnosis
             ↓
       Human Approval
             ↓
            END
    """

    graph_builder = StateGraph(
        AgentGraphState
    )

    graph_builder.add_node(
        "llm",
        llm_node,
    )

    graph_builder.add_node(
        "tools",
        tool_node,
    )

    graph_builder.add_node(
        "diagnosis",
        diagnosis_node,
    )

    graph_builder.add_node(
        "human_approval",
        human_approval_node,
    )

    graph_builder.set_entry_point(
        "llm"
    )

    graph_builder.add_conditional_edges(
        "llm",
        route_after_llm,
        {
            "tools": "tools",
            "diagnosis": "diagnosis",
        },
    )

    graph_builder.add_edge(
        "tools",
        "llm",
    )

    graph_builder.add_edge(
        "diagnosis",
        "human_approval",
    )

    graph_builder.add_edge(
        "human_approval",
        END,
    )

    return graph_builder.compile()


def main():
    print(
        "\n========== "
        "LangGraph Agent Start "
        "=========="
    )

    fabops_state = FabOpsState()

    initial_state: AgentGraphState = {
        "messages": [
            {
                "role": "system",
                "content": """
You are FabOps AI Agent.

You help semiconductor manufacturing engineers
diagnose equipment problems.

Use available MES tools when you need real
equipment, alarm, sensor, maintenance,
or lot information.

Do not call tools unnecessarily.

After collecting enough information,
stop calling tools and allow the
Diagnosis Node to analyze the data.
""",
            },
            {
                "role": "user",
                "content": (
                    "为什么 ETCH_01 最近一直出现 "
                    "E2034？帮我分析一下。"
                ),
            },
        ],
        "fabops_state": fabops_state,
        "assistant_message": None,
        "human_approved": None,
    }

    graph = build_graph()

    result = graph.invoke(
        initial_state
    )

    final_state = result["fabops_state"]

    print(
        "\n========== Final FabOps State =========="
    )

    print(
        f"Equipment: "
        f"{final_state.equipment_name}"
    )

    print(
        f"Equipment Status: "
        f"{final_state.equipment_status}"
    )

    print(
        f"Recent Alarms: "
        f"{len(final_state.recent_alarms)}"
    )

    print(
        f"Sensor Data: "
        f"{len(final_state.sensor_data)}"
    )

    print(
        f"Maintenance Records: "
        f"{len(final_state.maintenance_records)}"
    )

    print(
        f"Recent Lots: "
        f"{len(final_state.recent_lots)}"
    )

    print(
        f"Diagnosis: "
        f"{final_state.diagnosis}"
    )
    
    print(
        f"Human Approved: "
        f"{result['human_approved']}"
    )



if __name__ == "__main__":
    main()