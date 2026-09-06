from pydantic import BaseModel, Field


class RootCause(BaseModel):
    cause: str
    confidence: float = Field(
        ge=0.0,
        le=1.0,
    )


class DiagnosisResult(BaseModel):
    equipment: str
    alarm_code: str
    root_causes: list[RootCause]
    evidence: list[str]
    recommendations: list[str]
    uncertainty: list[str]