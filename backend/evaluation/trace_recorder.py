from typing import Any


def create_initial_trace(
    case_id: str,
    question: str,
) -> dict[str, Any]:
    """
    创建一个空的 Agent Trace。

    Trace 是纯 Python 基础数据结构，
    方便 LangGraph Checkpoint 和 JSON 持久化。
    """

    return {
        "case_id": case_id,
        "question": question,
        "question_type": None,
        "question_confidence": None,
        "question_reason": None,
        "policy": None,
        "policy_reason": None,
        "outcome": None,
        "equipment_name": None,
        "alarm_code": None,
        "tool_calls": [],
        "evidence": {},
        "diagnosis": None,
        "requires_human_approval": None,
        "human_approved": None,
        "work_order_no": None,
    }


def record_outcome(
    trace: dict[str, Any],
    outcome: str,
) -> None:
    """
    记录本次请求的最终去向。

    refused_out_of_scope 表示未进入 Agent Graph，
    没有任何 Tool Call 与诊断结果。
    """

    trace["outcome"] = outcome


def record_question_type(
    trace: dict[str, Any],
    classification: dict[str, Any],
) -> None:
    """
    记录问题分类结果。

    分类是策略层输入，
    需要单独落盘以便核对分类是否正确。
    """

    trace["question_type"] = classification.get(
        "category"
    )

    trace["question_confidence"] = classification.get(
        "confidence"
    )

    trace["question_reason"] = classification.get(
        "reason"
    )


def record_tool_call(
    trace: dict[str, Any],
    tool_name: str,
    arguments: dict[str, Any],
) -> int:
    """
    记录一次 Tool Call。

    返回：
        当前 tool call 在 trace["tool_calls"] 中的 index
    """

    trace["tool_calls"].append(
        {
            "name": tool_name,
            "arguments": arguments,
            "result": None,
            "success": False,
        }
    )

    return len(trace["tool_calls"]) - 1


def record_tool_result(
    trace: dict[str, Any],
    tool_call_index: int,
    result: Any,
) -> None:
    """
    把 Tool 的真实返回结果写入对应 Tool Call。
    """

    tool_call = trace["tool_calls"][tool_call_index]

    tool_call["result"] = result

    if isinstance(result, dict):
        tool_call["success"] = result.get(
            "success",
            True,
        )
    else:
        tool_call["success"] = True


def record_diagnosis(
    trace: dict[str, Any],
    diagnosis: str,
) -> None:
    """
    记录 Agent 最终 Diagnosis。
    """

    trace["diagnosis"] = diagnosis


def record_human_approval(
    trace: dict[str, Any],
    approved: bool,
) -> None:
    """
    记录 Human-in-the-loop 最终结果。
    """

    trace["human_approved"] = approved


def update_trace_context(
    trace: dict[str, Any],
    *,
    equipment_name: str | None = None,
    alarm_code: str | None = None,
    evidence: dict[str, Any] | None = None,
) -> None:
    """
    更新 Trace 的业务上下文。
    """

    if equipment_name is not None:
        trace["equipment_name"] = equipment_name

    if alarm_code is not None:
        trace["alarm_code"] = alarm_code

    if evidence is not None:
        trace["evidence"] = evidence