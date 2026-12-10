from fastapi import APIRouter
from pydantic import BaseModel

from backend.app.agent.service import (
    resume_approval,
    run_diagnosis,
)


router = APIRouter(
    prefix="/agent",
    tags=["Agent"],
)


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

    return run_diagnosis(
        equipment_name=request.equipment_name,
        alarm_code=request.alarm_code,
    )


@router.post("/approve")
def approve_agent(
    request: ApprovalRequest,
) -> dict:
    """
    恢复被 interrupt() 暂停的 Agent Graph。
    """

    return resume_approval(
        thread_id=request.thread_id,
        approved=request.approved,
    )