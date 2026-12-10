from typing import Any

from langgraph.types import interrupt

from backend.evaluation.trace_recorder import (
    record_human_approval,
)


def human_approval_node(
    state: dict[str, Any],
) -> dict[str, Any]:
    """
    Human-in-the-loop Node

    使用 LangGraph interrupt()
    暂停 Graph 并等待人工决定。

    Checkpoint 会保存当前 Graph State。
    """

    print(
        "\n========== Human Approval =========="
    )

    fabops_state = state["fabops_state"]
    trace = state["trace"]

    diagnosis = fabops_state["diagnosis"]

    if not diagnosis:
        raise RuntimeError(
            "No diagnosis available for human approval."
        )

    approval_request = {
        "message": (
            "The Agent has completed the diagnosis "
            "and recommends the actions above."
        ),
        "equipment": fabops_state["equipment_name"],
        "diagnosis": diagnosis["content"],
        "question": (
            "Approve the Agent recommendation?"
        ),
    }

    print("\nAgent Diagnosis:")
    print(diagnosis["content"])

    print(
        "\nThe Agent is waiting for human approval."
    )

    approved = interrupt(
        approval_request
    )

    approved_text = str(
        approved
    ).strip().lower()

    human_approved = (
        approved_text in {"y", "yes"}
        or approved is True
    )

    if human_approved:
        print(
            "\n[Human Decision] APPROVED"
        )
    else:
        print(
            "\n[Human Decision] REJECTED"
        )

    record_human_approval(
        trace=trace,
        approved=human_approved,
    )

    return {
        "human_approved": human_approved,
        "fabops_state": fabops_state,
        "trace": trace,
    }