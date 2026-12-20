import json
import os
from pathlib import Path
from typing import Any, TypedDict

from dotenv import load_dotenv
from openai import OpenAI

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, StateGraph
from langgraph.types import Command, interrupt

from backend.app.llm.agent_tools import TOOLS
from backend.app.llm.tools import (
    get_equipment_status,
    get_recent_alarms,
    get_sensor_data,
    get_maintenance_records,
    get_recent_lots,
)
from backend.evaluation.run_evaluation import (
    main as run_evaluation,
)
from backend.evaluation.trace_recorder import (
    create_initial_trace,
    record_diagnosis,
    record_human_approval,
    record_tool_call,
    record_tool_result,
    update_trace_context,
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


PROJECT_ROOT = Path(__file__).resolve().parents[1]

TRACE_DIR = (
    PROJECT_ROOT
    / "backend"
    / "evaluation"
    / "traces"
)

TRACE_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


class FabOpsGraphState(TypedDict):
    """
    Serializable FabOps business state.

    Only basic Python data types are stored here
    so that LangGraph Checkpoint can serialize them.
    """

    equipment_name: str | None
    alarm_code: str | None

    equipment_status: dict[str, Any] | None
    recent_alarms: list[dict[str, Any]]
    sensor_data: list[dict[str, Any]]
    maintenance_records: list[dict[str, Any]]
    recent_lots: list[dict[str, Any]]

    retrieved_knowledge: list[dict[str, Any]]
    diagnosis: dict[str, Any] | None


class AgentGraphState(TypedDict):
    """
    LangGraph execution state.

    All fields use serializable Python data types.
    """

    messages: list[dict[str, Any]]
    fabops_state: FabOpsGraphState
    assistant_message: dict[str, Any] | None
    human_approved: bool | None
    trace: dict[str, Any]


TOOL_MAP = {
    "get_equipment_status": get_equipment_status,
    "get_recent_alarms": get_recent_alarms,
    "get_sensor_data": get_sensor_data,
    "get_maintenance_records": get_maintenance_records,
    "get_recent_lots": get_recent_lots,
}


def create_initial_fabops_state() -> FabOpsGraphState:
    """
    创建初始 FabOps Graph State。
    """

    return {
        "equipment_name": None,
        "alarm_code": None,
        "equipment_status": None,
        "recent_alarms": [],
        "sensor_data": [],
        "maintenance_records": [],
        "recent_lots": [],
        "retrieved_knowledge": [],
        "diagnosis": None,
    }


def execute_tool(
    tool_call,
    trace: dict[str, Any],
) -> dict[str, Any]:
    """
    根据 LLM 返回的 tool_call 执行对应 Tool，
    同时把 Tool Call 和 Tool Result 写入 Trace。
    """

    tool_name = tool_call["function"]["name"]

    arguments = json.loads(
        tool_call["function"]["arguments"]
    )

    print(f"\n[Tool] {tool_name}")
    print(f"[Arguments] {arguments}")

    tool_call_index = record_tool_call(
        trace=trace,
        tool_name=tool_name,
        arguments=arguments,
    )

    tool_function = TOOL_MAP.get(tool_name)

    if tool_function is None:
        result = {
            "success": False,
            "error": f"Unknown tool: {tool_name}",
        }

        record_tool_result(
            trace=trace,
            tool_call_index=tool_call_index,
            result=result,
        )

        return result

    try:
        result = tool_function(**arguments)

    except Exception as exc:
        result = {
            "success": False,
            "error": str(exc),
        }

    print(f"[Tool Result] {result}")

    record_tool_result(
        trace=trace,
        tool_call_index=tool_call_index,
        result=result,
    )

    return result


def update_fabops_state(
    state: FabOpsGraphState,
    tool_name: str,
    result: dict[str, Any],
) -> None:
    """
    将 Tool 查询结果保存到可序列化的 FabOpsGraphState。
    """

    if tool_name == "get_equipment_status":
        equipment = result.get("equipment")

        if equipment:
            state["equipment_status"] = equipment
            state["equipment_name"] = equipment.get("name")

    elif tool_name == "get_recent_alarms":
        state["recent_alarms"] = result.get(
            "alarms",
            [],
        )

    elif tool_name == "get_sensor_data":
        state["sensor_data"] = result.get(
            "sensor_data",
            [],
        )

    elif tool_name == "get_maintenance_records":
        state["maintenance_records"] = result.get(
            "maintenance_records",
            [],
        )

    elif tool_name == "get_recent_lots":
        state["recent_lots"] = result.get(
            "lots",
            [],
        )


def llm_node(
    state: AgentGraphState,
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

    response = client.chat.completions.create(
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


def tool_node(
    state: AgentGraphState,
) -> dict[str, Any]:
    """
    Tool Node

    执行 LLM 返回的所有 Tool Calls，
    并把查询结果写入 messages、
    FabOps State 和 Evaluation Trace。
    """

    print("\n========== Tool Node ==========")

    assistant_message = state["assistant_message"]

    if not assistant_message:
        raise RuntimeError(
            "Missing assistant message."
        )

    fabops_state = state["fabops_state"]
    trace = state["trace"]

    new_messages = list(
        state["messages"]
    )

    for tool_call in assistant_message["tool_calls"]:
        result = execute_tool(
            tool_call=tool_call,
            trace=trace,
        )

        tool_name = tool_call["function"]["name"]

        update_fabops_state(
            fabops_state,
            tool_name,
            result,
        )

        new_messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": json.dumps(
                    result,
                    ensure_ascii=False,
                ),
            }
        )

    update_trace_context(
        trace,
        equipment_name=fabops_state["equipment_name"],
        alarm_code=fabops_state["alarm_code"],
        evidence={
            "equipment_status": (
                fabops_state["equipment_status"]
                is not None
            ),
            "recent_alarms": bool(
                fabops_state["recent_alarms"]
            ),
            "sensor_data": bool(
                fabops_state["sensor_data"]
            ),
            "maintenance_records": bool(
                fabops_state["maintenance_records"]
            ),
            "recent_lots": bool(
                fabops_state["recent_lots"]
            ),
        },
    )

    return {
        "messages": new_messages,
        "fabops_state": fabops_state,
        "trace": trace,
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
    trace = state["trace"]

    diagnosis_prompt = f"""
You are a semiconductor manufacturing equipment
failure diagnosis assistant.

Use the following FabOps data to diagnose the equipment problem.

Equipment:
{json.dumps(
    fabops_state["equipment_status"],
    ensure_ascii=False,
    indent=2,
)}

Recent Alarms:
{json.dumps(
    fabops_state["recent_alarms"],
    ensure_ascii=False,
    indent=2,
)}

Sensor Data:
{json.dumps(
    fabops_state["sensor_data"],
    ensure_ascii=False,
    indent=2,
)}

Maintenance Records:
{json.dumps(
    fabops_state["maintenance_records"],
    ensure_ascii=False,
    indent=2,
)}

Recent Lots:
{json.dumps(
    fabops_state["recent_lots"],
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
Do not directly execute or assume approval for
high-risk equipment actions.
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

    fabops_state["diagnosis"] = {
        "content": diagnosis_content,
    }

    record_diagnosis(
        trace=trace,
        diagnosis=diagnosis_content,
    )

    update_trace_context(
        trace,
        equipment_name=fabops_state["equipment_name"],
        alarm_code=fabops_state["alarm_code"],
        evidence={
            "equipment_status": (
                fabops_state["equipment_status"]
                is not None
            ),
            "recent_alarms": bool(
                fabops_state["recent_alarms"]
            ),
            "sensor_data": bool(
                fabops_state["sensor_data"]
            ),
            "maintenance_records": bool(
                fabops_state["maintenance_records"]
            ),
            "recent_lots": bool(
                fabops_state["recent_lots"]
            ),
        },
    )

    print("\n========== Diagnosis Result ==========")
    print(diagnosis_content)

    return {
        "fabops_state": fabops_state,
        "trace": trace,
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

    if not assistant_message:
        raise RuntimeError(
            "Missing assistant message."
        )

    if assistant_message["tool_calls"]:
        return "tools"

    return "diagnosis"


def human_approval_node(
    state: AgentGraphState,
) -> dict[str, Any]:
    """
    Human-in-the-loop Node

    使用 LangGraph interrupt()
    暂停 Graph 并等待人工决定。

    Checkpoint 会保存当前 Graph State。
    """

    print(
        "\n========== Human Approval =========="
    )

    fabops_state = state["fabops_state"]
    trace = state["trace"]

    diagnosis = fabops_state["diagnosis"]

    if not diagnosis:
        raise RuntimeError(
            "No diagnosis available for human approval."
        )

    approval_request = {
        "message": (
            "The Agent has completed the diagnosis "
            "and recommends the actions above."
        ),
        "equipment": fabops_state["equipment_name"],
        "diagnosis": diagnosis["content"],
        "question": (
            "Approve the Agent recommendation?"
        ),
    }

    print("\nAgent Diagnosis:")
    print(diagnosis["content"])

    print(
        "\nThe Agent is waiting for human approval."
    )

    approved = interrupt(
        approval_request
    )

    approved_text = str(
        approved
    ).strip().lower()

    human_approved = (
        approved_text in {"y", "yes"}
        or approved is True
    )

    if human_approved:
        print(
            "\n[Human Decision] APPROVED"
        )
    else:
        print(
            "\n[Human Decision] REJECTED"
        )

    record_human_approval(
        trace=trace,
        approved=human_approved,
    )

    return {
        "human_approved": human_approved,
        "fabops_state": fabops_state,
        "trace": trace,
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

    Checkpointer:
        InMemorySaver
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

    checkpointer = InMemorySaver()

    return graph_builder.compile(
        checkpointer=checkpointer
    )


def save_trace(
    trace: dict[str, Any],
) -> Path:
    """
    保存最终 Trace。
    """

    trace_path = (
        TRACE_DIR
        / f"{trace['case_id']}.json"
    )

    with trace_path.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            trace,
            file,
            ensure_ascii=False,
            indent=2,
        )

    return trace_path


def main():
    print(
        "\n========== "
        "LangGraph Agent Start "
        "=========="
    )

    case_id = "E2034-001"

    question = (
        "为什么 ETCH_01 最近一直出现 "
        "E2034？帮我分析一下。"
    )

    trace = create_initial_trace(
        case_id=case_id,
        question=question,
    )

    trace["equipment_name"] = "ETCH_01"
    trace["alarm_code"] = "E2034"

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

The Agent may recommend high-risk actions,
but such actions always require human approval.
""",
            },
            {
                "role": "user",
                "content": question,
            },
        ],
        "fabops_state": create_initial_fabops_state(),
        "assistant_message": None,
        "human_approved": None,
        "work_order_requested": True,
        "trace": trace,
    }

    graph = build_graph()

    config = {
        "configurable": {
            "thread_id": (
                "fabops-etch-01-e2034-demo"
            )
        }
    }

    print(
        "\n========== First Invoke =========="
    )

    result = graph.invoke(
        initial_state,
        config,
    )

    if "__interrupt__" in result:
        print(
            "\n========== Graph Interrupted =========="
        )

        print(
            result["__interrupt__"]
        )

        approval = input(
            "\nEnter approval [y/n]: "
        ).strip().lower()

        print(
            "\n========== Resume Graph =========="
        )

        result = graph.invoke(
            Command(
                resume=approval
            ),
            config,
        )

    final_state = result["fabops_state"]
    final_trace = result["trace"]

    trace_path = save_trace(
        final_trace
    )

    print(
        "\n========== Trace Saved =========="
    )

    print(
        f"Path: {trace_path}"
    )
    print(
    "\n========== Automatic Evaluation =========="
   )

    evaluation_passed = run_evaluation(
        case_id
    )

    print(
    "\n========== Evaluation Result =========="
    )

    print(
    "Overall:",
    "PASS" if evaluation_passed else "FAIL",
    )
    
    
    print(
        "\n========== Final FabOps State =========="
    )

    print(
        f"Equipment: "
        f"{final_state['equipment_name']}"
    )

    print(
        f"Equipment Status: "
        f"{final_state['equipment_status']}"
    )

    print(
        f"Recent Alarms: "
        f"{len(final_state['recent_alarms'])}"
    )

    print(
        f"Sensor Data: "
        f"{len(final_state['sensor_data'])}"
    )

    print(
        f"Maintenance Records: "
        f"{len(final_state['maintenance_records'])}"
    )

    print(
        f"Recent Lots: "
        f"{len(final_state['recent_lots'])}"
    )

    print(
        f"Human Approved: "
        f"{result['human_approved']}"
    )

    print(
        f"Diagnosis: "
        f"{final_state['diagnosis']}"
    )


if __name__ == "__main__":
    main()