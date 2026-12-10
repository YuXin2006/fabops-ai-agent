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

After collecting enough information,
stop calling tools and allow the
Diagnosis Node to analyze the data.

The Agent may recommend high-risk actions,
but such actions always require human approval.
"""


DIAGNOSIS_SYSTEM_PROMPT = (
    "You are a FabOps equipment "
    "diagnosis assistant."
)


def build_diagnosis_prompt(
    fabops_state: dict[str, Any],
) -> str:
    """
    根据已经收集到的 FabOps 数据，
    生成 Diagnosis Node 使用的 Prompt。
    """

    return f"""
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