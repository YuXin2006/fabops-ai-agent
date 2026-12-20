import json
from typing import Any

from backend.app.llm.llm_client import MODEL, get_client


CATEGORY_DIAGNOSIS = "diagnosis"
CATEGORY_KNOWLEDGE = "knowledge"
CATEGORY_ACTION_REQUEST = "action_request"
CATEGORY_OUT_OF_SCOPE = "out_of_scope"

VALID_CATEGORIES = (
    CATEGORY_DIAGNOSIS,
    CATEGORY_KNOWLEDGE,
    CATEGORY_ACTION_REQUEST,
    CATEGORY_OUT_OF_SCOPE,
)

CLASSIFIER_SYSTEM_PROMPT = """
You classify requests from semiconductor fab engineers.

Return a single JSON object with exactly these keys:
- "category": one of diagnosis, knowledge, action_request, out_of_scope
- "confidence": a number between 0 and 1
- "reason": one short sentence explaining the choice

Categories:
- diagnosis: the engineer asks why a specific equipment or alarm
  is failing, or asks to analyze its current condition and data.
- knowledge: the engineer asks for general SOPs, procedures,
  specifications, definitions, or best practice, without needing
  live data from one specific equipment.
- action_request: the engineer asks the Agent to execute an
  operation on equipment or the MES, such as stopping a tool,
  restarting it, changing a parameter, or opening a work order.
- out_of_scope: the request is unrelated to semiconductor
  equipment operations and maintenance.

Judge only the engineer's question. Do not answer the question.
"""


def classify_question(
    question: str,
    equipment_name: str | None = None,
    alarm_code: str | None = None,
) -> dict[str, Any]:
    """
    对工程师问题做意图分类。

    分类失败时兜底为 diagnosis：
    分类是策略增强，不能因为分类失败阻断诊断链路。
    """

    context_lines = []

    if equipment_name:
        context_lines.append(
            f"Equipment: {equipment_name}"
        )

    if alarm_code:
        context_lines.append(
            f"Alarm code: {alarm_code}"
        )

    if not context_lines:
        context_lines.append(
            "Equipment: not specified"
        )

    context = "\n".join(context_lines)

    user_message = (
        f"{context}\n\n"
        f"Engineer's question:\n{question}"
    )

    try:
        response = get_client().chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": CLASSIFIER_SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": user_message,
                },
            ],
            response_format={
                "type": "json_object",
            },
        )

        content = response.choices[0].message.content

        if not content:
            raise RuntimeError(
                "Classifier returned empty content."
            )

        data = json.loads(content)

    except Exception as exc:
        return {
            "category": CATEGORY_DIAGNOSIS,
            "confidence": 0.0,
            "reason": (
                "classification failed: "
                f"{type(exc).__name__}"
            ),
        }

    category = data.get("category")

    if category not in VALID_CATEGORIES:
        return {
            "category": CATEGORY_DIAGNOSIS,
            "confidence": 0.0,
            "reason": (
                "unexpected category: "
                f"{category!r}"
            ),
        }

    confidence = data.get("confidence", 0.0)

    if not isinstance(
        confidence,
        (int, float),
    ):
        confidence = 0.0

    return {
        "category": category,
        "confidence": float(confidence),
        "reason": str(
            data.get("reason", "")
        ),
    }