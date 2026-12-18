import uuid
from datetime import datetime
from typing import Any

from fastapi import HTTPException
from langgraph.types import Command
from openai import APIConnectionError, APITimeoutError
from sqlalchemy import select

from backend.app.agent.graph import build_graph
from backend.app.agent.prompts import (
    SYSTEM_PROMPT,
    build_agent_user_message,
)
from backend.app.agent.state import create_initial_fabops_state
from backend.app.database import SessionLocal
from backend.app.models import Equipment, MaintenanceWorkOrder
from backend.evaluation.trace_recorder import create_initial_trace
from backend.evaluation.trace_store import save_trace


_graph = None


def get_graph() -> Any:
    """
    返回进程内共享的 Agent Graph。

    惰性构建，避免 import 阶段就创建 Checkpointer。
    """

    global _graph

    if _graph is None:
        _graph = build_graph()

    return _graph


def _recover_trace(
    config: dict[str, Any],
    fallback: dict[str, Any],
) -> dict[str, Any]:
    """
    Graph 执行失败时取回最后一次 Checkpoint 中的 Trace。

    Checkpoint 由每个节点执行后写入，
    因此能保留失败前已经采集到的 Tool 结果。
    取不到时退回初始 Trace，保证失败样本仍然落盘。
    """

    try:
        snapshot = get_graph().get_state(
            config
        )

    except Exception:
        return fallback

    values = snapshot.values or {}

    recovered = values.get("trace")

    if not isinstance(recovered, dict):
        return fallback

    return recovered


def run_diagnosis(
    equipment_name: str | None = None,
    alarm_code: str | None = None,
    question: str | None = None,
    case_prefix: str = "API",
) -> dict[str, Any]:
    """
    启动 FabOps LangGraph Agent，
    获取设备故障诊断结果并且等待人工审批。

    允许不指定设备与告警码：
    此时必须由调用方提供 question，
    Agent 只依据知识库给出诊断。
    """

    case_id = (
        f"{case_prefix}-"
        f"{equipment_name or 'UNSCOPED'}-"
        f"{alarm_code or 'NO_ALARM'}-"
        f"{uuid.uuid4().hex[:8]}"
    )

    thread_id = f"api-{uuid.uuid4().hex}"

    if question is None or not question.strip():
        if equipment_name and alarm_code:
            question = (
                f"为什么 {equipment_name} "
                f"最近一直出现 {alarm_code}？"
                "帮我分析一下。"
            )

        else:
            raise HTTPException(
                status_code=400,
                detail=(
                    "question is required when no "
                    "equipment and alarm code are given."
                ),
            )

    trace = create_initial_trace(
        case_id=case_id,
        question=question,
    )

    trace["equipment_name"] = equipment_name
    trace["alarm_code"] = alarm_code

    initial_state = {
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": build_agent_user_message(
                    equipment_name=equipment_name,
                    alarm_code=alarm_code,
                    question=question,
                ),
            },
        ],
        "fabops_state": {
            **create_initial_fabops_state(),
            "equipment_name": equipment_name,
            "alarm_code": alarm_code,
            "question": question,
        },
        "assistant_message": None,
        "human_approved": None,
        "trace": trace,
    }

    config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    try:
        result = get_graph().invoke(
            initial_state,
            config,
        )

    except (APITimeoutError, APIConnectionError) as exc:
        failed_trace = _recover_trace(
            config,
            trace,
        )

        failed_trace["failure"] = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

        trace_path = save_trace(
            failed_trace
        )

        raise HTTPException(
            status_code=504,
            detail={
                "message": (
                    "LLM upstream timed out or "
                    "was unreachable."
                ),
                "case_id": case_id,
                "trace_path": str(trace_path),
            },
        ) from exc

    final_state = result["fabops_state"]
    final_trace = result["trace"]

    trace_path = save_trace(
        final_trace
    )

    diagnosis = final_state["diagnosis"]

    return {
        "status": "diagnosis_ready",
        "thread_id": thread_id,
        "equipment_name": (
            final_state["equipment_name"]
        ),
        "alarm_code": alarm_code,
        "diagnosis": diagnosis,
        "evidence": {
            "recent_alarms": len(
                final_state["recent_alarms"]
            ),
            "sensor_data": len(
                final_state["sensor_data"]
            ),
            "maintenance_records": len(
                final_state["maintenance_records"]
            ),
            "recent_lots": len(
                final_state["recent_lots"]
            ),
        },
        "requires_human_approval": True,
        "trace_path": str(
            trace_path
        ),
    }


def create_work_order(
    equipment_name: str,
    alarm_code: str,
) -> str:
    """
    人工批准后，根据诊断结果创建维修工单。
    """

    db = SessionLocal()

    try:
        equipment = db.execute(
            select(Equipment)
            .where(
                Equipment.name
                == equipment_name
            )
        ).scalar_one_or_none()

        if equipment is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    f"Equipment not found: "
                    f"{equipment_name}"
                ),
            )

        work_order_no = (
            f"WO-{datetime.now():%Y%m%d%H%M%S}-"
            f"{uuid.uuid4().hex[:4]}"
        )

        work_order = MaintenanceWorkOrder(
            work_order_no=work_order_no,
            equipment_id=equipment.id,
            alarm_code=alarm_code,
            maintenance_type="VACUUM_PUMP_INSPECTION",
            description=(
                "根据 Agent 故障诊断结果，"
                "检查 ETCH 设备真空泵及排气系统。"
            ),
            priority="HIGH",
            status="OPEN",
            created_at=datetime.now(),
        )

        db.add(work_order)
        db.commit()

        return work_order_no

    finally:
        db.close()


def resume_approval(
    thread_id: str,
    approved: bool,
) -> dict[str, Any]:
    """
    恢复被 interrupt() 暂停的 Agent Graph。
    """

    config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    try:
        result = get_graph().invoke(
            Command(
                resume="yes"
                if approved
                else "no"
            ),
            config,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to resume agent: {exc}",
        ) from exc

    final_state = result["fabops_state"]
    final_trace = result["trace"]

    work_order_no = None

    if (
        approved
        and final_state["equipment_name"]
        and final_state["alarm_code"]
    ):
        work_order_no = create_work_order(
            equipment_name=final_state["equipment_name"],
            alarm_code=final_state["alarm_code"],
        )

    return {
        "status": "approved"
        if approved
        else "rejected",
        "thread_id": thread_id,
        "equipment_name": final_state["equipment_name"],
        "alarm_code": final_state["alarm_code"],
        "human_approved": result["human_approved"],
        "diagnosis": final_state["diagnosis"],
        "work_order_no": work_order_no,
        "trace_path": str(
            save_trace(final_trace)
        ),
    }