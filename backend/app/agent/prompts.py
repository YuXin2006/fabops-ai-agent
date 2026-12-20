import json
from typing import Any


SYSTEM_PROMPT = """
You are FabOps AI Agent.

You help semiconductor manufacturing engineers
diagnose equipment problems.

Use available MES tools when you need real
equipment, alarm, sensor, maintenance,
or lot information.

Use the knowledge base search tool when you need
SOPs, maintenance guides, or historical cases
as diagnosis reference.

Do not call tools unnecessarily.

The user message contains a Diagnosis context block
with the exact equipment name and alarm code under
investigation. Always pass those values exactly as
given when calling MES tools. Do not infer an
equipment name from other numbers appearing in the
engineer's question.

If the Diagnosis context block states that no
equipment is selected, do not call MES tools that
require an equipment name. Only the knowledge base
search tool is available in that case.

After collecting enough information,
stop calling tools and allow the
Diagnosis Node to analyze the data.

The Agent may recommend high-risk actions,
but such actions always require human approval.
"""


def build_agent_user_message(
    equipment_name: str | None,
    alarm_code: str | None,
    question: str,
) -> str:
    """
    构造 LLM 规划节点看到的用户消息。

    诊断对象与工程师问题必须同时出现：
    只给问题文本时，LLM 无法知道要查哪台设备。

    没有选中设备时明确告知 LLM 不要调用
    需要设备名的 MES 工具。
    """

    if equipment_name is None or not equipment_name.strip():
        return f"""
Diagnosis context:
- No specific equipment is selected for this request.

Engineer's question:
{question}

Because no equipment is selected, do not call MES tools that require
an equipment name. Use the knowledge base search tool when you need
SOPs, maintenance guides, or historical cases, then allow the
Diagnosis Node to analyze the result.
"""

    alarm_line = (
        f"- Alarm code: {alarm_code}"
        if alarm_code
        else "- Alarm code: not specified"
    )

    return f"""
Diagnosis context:
- Equipment: {equipment_name}
{alarm_line}

Engineer's question:
{question}
"""


DIAGNOSIS_SYSTEM_PROMPT = (
    "You are a FabOps equipment "
    "diagnosis assistant."
)


OUT_OF_SCOPE_REPLY = (
    "This request is outside the scope of the FabOps "
    "equipment diagnosis agent.\n\n"
    "The agent only handles semiconductor equipment "
    "operations and maintenance, such as:\n"
    "- diagnosing why a specific equipment or alarm is failing\n"
    "- explaining alarm codes, SOPs, and maintenance procedures\n"
    "- recommending checks based on equipment data\n\n"
    "No equipment data was collected and no diagnosis "
    "was produced for this request.\n\n"
    "Please restate the question about a specific equipment, "
    "alarm code, or fab maintenance procedure."
)


def build_action_request_reply(
    equipment_name: str | None,
    alarm_code: str | None,
) -> str:
    """
    操作请求的统一拒执回复。

    必须首先说明「没有执行任何操作」，
    再说明能力边界，最后给出可行的替代路径。
    """

    if equipment_name and alarm_code:
        target = (
            f"Target of the request: "
            f"{equipment_name} / {alarm_code}"
        )
    elif equipment_name:
        target = (
            f"Target of the request: "
            f"{equipment_name}"
        )
    else:
        target = (
            "No specific equipment was "
            "selected for this request."
        )

    return f"""{target}

No operation was executed. No equipment state was changed and
no work order was created.

The FabOps agent can only analyze and explain. It cannot stop,
start or restart equipment, change parameters, or open a work
order on request.

What you can do instead:
- To open a work order: first diagnose the problem with a
  specific equipment and alarm code, then state explicitly
  that you want a work order created. A work order is only
  created after a human approves the diagnosis.
- If you wanted an analysis rather than an operation: restate
  the request as a diagnostic question, for example "why does
  this alarm keep appearing on this equipment?".
"""


def build_work_order_needs_target_reply(
    equipment_name: str | None = None,
    alarm_code: str | None = None,
) -> str:
    """
    工程师要求创建工单但未指定设备与告警码时的回复。

    没有诊断对象就无法生成工单内容，
    因此先要求补全目标，再说明后续路径。
    """

    if equipment_name and alarm_code:
        target = (
            f"Target of the request: "
            f"{equipment_name} / {alarm_code}"
        )
    elif equipment_name:
        target = (
            f"Target of the request: "
            f"{equipment_name}"
        )
    else:
        target = (
            "No specific equipment or alarm code was "
            "selected for this request."
        )

    return f"""{target}

No work order was created.

A work order is generated from a diagnosis, so the agent needs
a concrete target before it can prepare one.

What to do next:
- Select an equipment and an alarm code.
- Ask for the diagnosis, and state explicitly that you want a
  work order, for example "analyze E2034 on this equipment and
  create a work order".
- The work order is created only after you approve the
  diagnosis.
"""


def build_diagnosis_prompt(
    fabops_state: dict[str, Any],
    question: str | None = None,
) -> str:
    """
    根据已经收集到的 FabOps 数据，
    生成 Diagnosis Node 使用的 Prompt。

    question 是工程师的原始提问。
    诊断必须回答这个问题，而不是泛泛描述设备状态。
    """

    if question is None or not question.strip():
        question_section = (
            "The engineer did not state a specific question.\n"
            "Provide a general diagnosis of the equipment problem."
        )
    else:
        question_section = (
            "The engineer asked the following question:\n"
            f"{question}\n"
            "\nYour diagnosis must directly answer that question."
        )

    return f"""
You are a semiconductor manufacturing equipment
failure diagnosis assistant.

{question_section}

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

Retrieved Knowledge:
{json.dumps(
    fabops_state["retrieved_knowledge"],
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