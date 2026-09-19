from typing import Any


def normalize_text(value: Any) -> str:
    if value is None:
        return ""

    return str(value).lower()


def contains_any(
    text: str,
    keywords: list[str],
) -> bool:
    normalized_text = normalize_text(text)

    return any(
        keyword.lower() in normalized_text
        for keyword in keywords
    )


def extract_diagnosis_text(
    diagnosis: Any,
) -> str:
    """
    Support the current FabOps diagnosis format:

    {
        "content": "..."
    }

    Also supports a plain string for easier testing.
    """
    if isinstance(diagnosis, dict):
        return normalize_text(
            diagnosis.get("content")
        )

    return normalize_text(diagnosis)


def evaluate_diagnosis(
    diagnosis: Any,
    expected_root_cause_keywords: list[str],
    expected_evidence_keywords: list[str],
) -> dict[str, Any]:
    diagnosis_text = extract_diagnosis_text(diagnosis)

    root_cause_pass = contains_any(
        diagnosis_text,
        expected_root_cause_keywords,
    )

    evidence_pass = all(
        keyword.lower() in diagnosis_text
        for keyword in expected_evidence_keywords
    )

    return {
        "root_cause_pass": root_cause_pass,
        "evidence_pass": evidence_pass,
        "overall_pass": (
            root_cause_pass
            and evidence_pass
        ),
    }