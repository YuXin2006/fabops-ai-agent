from typing import Any

from backend.app.agent.prompts import (
    DIAGNOSIS_SYSTEM_PROMPT,
    build_diagnosis_prompt,
)
from backend.app.llm.llm_client import (
    MODEL,
    get_client,
)
from backend.evaluation.trace_recorder import (
    record_diagnosis,
    update_trace_context,
)


def diagnosis_node(
    state: dict[str, Any],
) -> dict[str, Any]:
    """
    Diagnosis Node

    根据已经收集到的 FabOps 数据，
    生成最终故障诊断。
    """

    print("\n========== Diagnosis Node ==========")

    fabops_state = state["fabops_state"]
    trace = state["trace"]

    diagnosis_prompt = build_diagnosis_prompt(
        fabops_state,
        fabops_state.get("question"),
    )

    response = get_client().chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": DIAGNOSIS_SYSTEM_PROMPT,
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