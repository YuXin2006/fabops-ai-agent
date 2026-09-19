import json
import os
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()


API_KEY = os.getenv("DEEPSEEK_API_KEY")

if not API_KEY:
    raise RuntimeError(
        "DEEPSEEK_API_KEY is not configured."
    )


MODEL = "deepseek-ai/DeepSeek-V4-Flash"


client = OpenAI(
    api_key=API_KEY,
    base_url="https://api.siliconflow.cn/v1",
)


JUDGE_SYSTEM_PROMPT = """
You are an evaluator for a semiconductor manufacturing
troubleshooting AI agent.

Your job is to evaluate the quality of the agent's response
using only:

1. The user's question
2. The evidence actually retrieved by the agent's tools
3. The agent's final diagnosis/answer

Do not invent missing evidence.

Do not assume a hidden ground-truth diagnosis.

Evaluate these four dimensions from 1 to 5.

1. Relevance
Does the response directly address the user's question
and stay focused on the requested troubleshooting task?

2. Groundedness
Are the important factual claims supported by the evidence
actually retrieved by the agent?
Penalize fabricated measurements, alarms, maintenance records,
equipment states, or other unavailable facts.

3. Completeness
Does the response cover the important parts required by the task,
such as diagnosis, supporting evidence, recommended actions,
and uncertainty or missing evidence, when those are requested?

4. Task Completion
Did the agent actually complete the troubleshooting task,
rather than merely restating observations or giving an incomplete answer?

Important rules:

- Observed facts and diagnosis/inference should be distinguished.
- A diagnosis does not have to match a hidden reference answer.
- Multiple plausible diagnoses are acceptable when they are supported
  by the available evidence.
- Missing evidence should be acknowledged rather than invented.
- Do not reward unsupported confidence.
- Do not penalize a response merely because it uses different wording
  from the evaluator or tool names.
- Base the evaluation on evidence and reasoning quality.

Return JSON only:

{
  "relevance": 1,
  "groundedness": 1,
  "completeness": 1,
  "task_completion": 1,
  "reasoning": "Concise explanation of the evaluation."
}
"""


def build_judge_prompt(
    question: str,
    agent_answer: str,
    evidence: Any,
) -> str:
    """
    Build the prompt sent to the LLM Judge.
    """

    return f"""
User Question:
{question}

Agent Final Answer:
{agent_answer}

Evidence Actually Retrieved by the Agent:
{json.dumps(
    evidence,
    ensure_ascii=False,
    indent=2,
)}

Evaluate the Agent Final Answer according to the rubric.
Return JSON only.
"""


def _extract_json_object(
    content: str,
) -> dict[str, Any]:
    """
    Parse JSON returned by the Judge.

    Handles both:
    1. normal JSON
    2. ```json ... ``` fenced output
    """

    cleaned = content.strip()

    if cleaned.startswith("```"):
        lines = cleaned.splitlines()

        if lines and lines[0].startswith("```"):
            lines = lines[1:]

        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]

        cleaned = "\n".join(lines).strip()

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        start = cleaned.find("{")
        end = cleaned.rfind("}")

        if start == -1 or end == -1 or end <= start:
            raise ValueError(
                "LLM Judge did not return valid JSON."
            ) from exc

        parsed = json.loads(
            cleaned[start:end + 1]
        )

    if not isinstance(parsed, dict):
        raise ValueError(
            "LLM Judge response must be a JSON object."
        )

    return parsed


def _validate_score(
    result: dict[str, Any],
    field: str,
) -> int:
    """
    Validate a single 1-5 Judge score.
    """

    value = result.get(field)

    if isinstance(value, bool):
        raise ValueError(
            f"Invalid Judge score for {field}: {value}"
        )

    try:
        score = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"Invalid Judge score for {field}: {value}"
        ) from exc

    if score < 1 or score > 5:
        raise ValueError(
            f"Judge score for {field} must be 1-5."
        )

    return score


def evaluate_with_llm_judge(
    question: str,
    agent_answer: str,
    evidence: Any,
) -> dict[str, Any]:
    """
    Run the LLM Judge and return a normalized evaluation result.
    """

    prompt = build_judge_prompt(
        question=question,
        agent_answer=agent_answer,
        evidence=evidence,
    )

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": JUDGE_SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0,
    )

    content = response.choices[0].message.content

    if content is None:
        raise RuntimeError(
            "LLM Judge returned empty content."
        )

    raw_result = _extract_json_object(content)

    relevance = _validate_score(
        raw_result,
        "relevance",
    )

    groundedness = _validate_score(
        raw_result,
        "groundedness",
    )

    completeness = _validate_score(
        raw_result,
        "completeness",
    )

    task_completion = _validate_score(
        raw_result,
        "task_completion",
    )

    reasoning = raw_result.get(
        "reasoning",
        "",
    )

    if not isinstance(reasoning, str):
        reasoning = str(reasoning)

    average_score = (
        relevance
        + groundedness
        + completeness
        + task_completion
    ) / 4

    return {
        "relevance": relevance,
        "groundedness": groundedness,
        "completeness": completeness,
        "task_completion": task_completion,
        "average_score": average_score,
        "reasoning": reasoning,
        "raw_response": raw_result,
    }