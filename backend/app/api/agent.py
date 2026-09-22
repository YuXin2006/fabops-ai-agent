import uuid

from fastapi import APIRouter
from pydantic import BaseModel
from langgraph.types import Command
from fastapi import HTTPException
from datetime import datetime

from sqlalchemy import select
from backend.app.database import SessionLocal
from backend.app.models import Equipment, MaintenanceWorkOrder

from backend.test_langgraph_agent import (
    build_graph,
    create_initial_fabops_state,
    create_initial_trace,
    save_trace,
)


router = APIRouter(
    prefix="/agent",
    tags=["Agent"],
)

agent_graph = build_graph()

class DiagnosisRequest(BaseModel):
    equipment_name: str
    alarm_code: str

class ApprovalRequest(BaseModel):
    thread_id: str
    approved: bool
    
@router.post("/diagnose")
def diagnose_equipment(
    request: DiagnosisRequest,
) -> dict:
    """
    启动 FabOps LangGraph Agent，
    获取设备故障诊断结果并且等待人工审批。
    """

    case_id = (
        f"API-{request.equipment_name}-"
        f"{request.alarm_code}-"
        f"{uuid.uuid4().hex[:8]}"
    )
    
    thread_id = f"api-{uuid.uuid4().hex}"

    question = (
        f"为什么 {request.equipment_name} "
        f"最近一直出现 {request.alarm_code}？"
        "帮我分析一下。"
    )

    trace = create_initial_trace(
        case_id=case_id,
        question=question,
    )

    trace["equipment_name"] = (
        request.equipment_name
    )

    trace["alarm_code"] = (
        request.alarm_code
    )

    initial_state = {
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
        "fabops_state": {
            **create_initial_fabops_state(),
            "equipment_name": request.equipment_name,
            "alarm_code": request.alarm_code,
        },
        "assistant_message": None,
        "human_approved": None,
        "trace": trace,
    }

    #graph = build_graph()

    config = {
    "configurable": {
        "thread_id": thread_id,
    }
}

    result = agent_graph.invoke(
        initial_state,
        config,
    )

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
        "alarm_code": request.alarm_code,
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
    
@router.post("/approve")
def approve_agent(
    request: ApprovalRequest,
) -> dict:
    """
    恢复被 interrupt() 暂停的 Agent Graph。
    """

    config = {
        "configurable": {
            "thread_id": request.thread_id,
        }
    }

    try:
        result = agent_graph.invoke(
            Command(
                resume="yes"
                if request.approved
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
    #如果人工批准 执行创建maintaicenance work order
    if request.approved:
        db = SessionLocal()

        try:
            equipment = db.execute(
                select(Equipment)
                .where(
                    Equipment.name
                    == final_state["equipment_name"]
                )
            ).scalar_one_or_none()

            if equipment is None:
                raise HTTPException(
                    status_code=404,
                    detail=(
                        f"Equipment not found: "
                        f"{final_state['equipment_name']}"
                    ),
                )

            work_order_no = (
                f"WO-{datetime.now():%Y%m%d%H%M%S}-"
                f"{uuid.uuid4().hex[:4]}"
            )

            work_order = MaintenanceWorkOrder(
                work_order_no=work_order_no,
                equipment_id=equipment.id,
                alarm_code=final_state["alarm_code"],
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

        finally:
            db.close()

    
    return {
        "status": "approved"
        if request.approved
        else "rejected",
        "thread_id": request.thread_id,
        "equipment_name": final_state["equipment_name"],
        "alarm_code": final_state["alarm_code"],
        "human_approved": result["human_approved"],
        "diagnosis": final_state["diagnosis"],
        "work_order_no": work_order_no,
        "trace_path": str(
            save_trace(final_trace)
        ),
    }