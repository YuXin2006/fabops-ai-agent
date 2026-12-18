from fastapi import APIRouter, HTTPException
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
    question: str | None = None


class ApprovalRequest(BaseModel):
    thread_id: str
    approved: bool


class AgentAskRequest(BaseModel):
    question: str
    equipment_name: str | None = None
    alarm_code: str | None = None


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
        question=request.question,
    )


@router.post("/ask")
def ask_agent(
    request: AgentAskRequest,
) -> dict:
    """
    自由文本入口。

    不强制先选中设备与告警码：
    工程师可以直接提出问题，
    也可以附带设备与告警码缩小范围。
    """

    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="question must not be empty.",
        )

    return run_diagnosis(
        equipment_name=request.equipment_name,
        alarm_code=request.alarm_code,
        question=request.question,
        case_prefix="ASK",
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