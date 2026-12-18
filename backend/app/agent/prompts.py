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