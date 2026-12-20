from typing import Any

from langgraph.types import Command

from backend.app.agent.graph import build_graph
from backend.app.agent.prompts import SYSTEM_PROMPT
from backend.app.agent.state import create_initial_fabops_state
from backend.evaluation.trace_recorder import create_initial_trace
from backend.evaluation.trace_store import save_trace


def main() -> None:
    from backend.evaluation.run_evaluation import (
        main as run_evaluation,
    )

    print(
        "\n========== "
        "LangGraph Agent Start "
        "=========="
    )

    case_id = "E2034-001"

    question = (
        "为什么 ETCH_01 最近一直出现 "
        "E2034？帮我分析一下。"
    )

    trace = create_initial_trace(
        case_id=case_id,
        question=question,
    )

    trace["equipment_name"] = "ETCH_01"
    trace["alarm_code"] = "E2034"

    initial_state: dict[str, Any] = {
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": question,
            },
        ],
        "fabops_state": create_initial_fabops_state(),
        "assistant_message": None,
        "human_approved": None,
        "work_order_requested": True,
        "trace": trace,
    }

    graph = build_graph()

    config = {
        "configurable": {
            "thread_id": (
                "fabops-etch-01-e2034-demo"
            )
        }
    }

    print(
        "\n========== First Invoke =========="
    )

    result = graph.invoke(
        initial_state,
        config,
    )

    if "__interrupt__" in result:
        print(
            "\n========== Graph Interrupted =========="
        )

        print(
            result["__interrupt__"]
        )

        approval = input(
            "\nEnter approval [y/n]: "
        ).strip().lower()

        print(
            "\n========== Resume Graph =========="
        )

        result = graph.invoke(
            Command(
                resume=approval
            ),
            config,
        )

    final_state = result["fabops_state"]
    final_trace = result["trace"]

    trace_path = save_trace(
        final_trace
    )

    print(
        "\n========== Trace Saved =========="
    )

    print(
        f"Path: {trace_path}"
    )
    print(
        "\n========== Automatic Evaluation =========="
    )

    evaluation_passed = run_evaluation(
        case_id
    )

    print(
        "\n========== Evaluation Result =========="
    )

    print(
        "Overall:",
        "PASS" if evaluation_passed else "FAIL",
    )

    print(
        "\n========== Final FabOps State =========="
    )

    print(
        f"Equipment: "
        f"{final_state['equipment_name']}"
    )

    print(
        f"Equipment Status: "
        f"{final_state['equipment_status']}"
    )

    print(
        f"Recent Alarms: "
        f"{len(final_state['recent_alarms'])}"
    )

    print(
        f"Sensor Data: "
        f"{len(final_state['sensor_data'])}"
    )

    print(
        f"Maintenance Records: "
        f"{len(final_state['maintenance_records'])}"
    )

    print(
        f"Recent Lots: "
        f"{len(final_state['recent_lots'])}"
    )

    print(
        f"Human Approved: "
        f"{result['human_approved']}"
    )

    print(
        f"Diagnosis: "
        f"{final_state['diagnosis']}"
    )


if __name__ == "__main__":
    main()