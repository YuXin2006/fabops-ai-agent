import json
from pathlib import Path
from typing import Any

from backend.evaluation.evaluators.llm_judge import (
    evaluate_with_llm_judge,
)
from backend.evaluation.evaluators.tool_evaluator import (
    evaluate_tool_selection,
    evaluate_tool_success,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    PROJECT_ROOT
    / "backend"
    / "evaluation"
    / "datasets"
    / "diagnosis_cases.json"
)

TRACE_DIR = (
    PROJECT_ROOT
    / "backend"
    / "evaluation"
    / "traces"
)


def load_json(path: Path) -> Any:
    with path.open(
        "r",
        encoding="utf-8",
    ) as file:
        return json.load(file)


def build_evidence_from_trace(
    trace: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Extract the actual tool outputs from the Agent Trace.

    The LLM Judge should evaluate against evidence that
    the Agent actually retrieved.
    """

    evidence = []

    for tool_call in trace.get(
        "tool_calls",
        [],
    ):
        evidence.append(
            {
                "tool_name": tool_call.get(
                    "name"
                ),
                "arguments": tool_call.get(
                    "arguments",
                    {},
                ),
                "result": tool_call.get(
                    "result"
                ),
                "success": tool_call.get(
                    "success",
                    False,
                ),
            }
        )

    return evidence


def main(case_id_filter: str | None = None) -> bool:
    test_cases = load_json(DATASET_PATH)

    total_cases = 0
    passed_cases = 0

    for case in test_cases:
        case_id = case["case_id"]
        if (
            case_id_filter is not None
            and case_id != case_id_filter
        ):
            continue
        trace_path = (
            TRACE_DIR
            / f"{case_id}.json"
        )

        print(
            f"\n========== "
            f"Evaluation: {case_id} "
            f"=========="
        )

        if not trace_path.exists():
            print(
                f"[ERROR] Trace not found: "
                f"{trace_path}"
            )
            continue

        trace = load_json(trace_path)

        total_cases += 1

        # --------------------------------------------------
        # 1. Tool Selection
        # --------------------------------------------------

        tool_selection_result = (
            evaluate_tool_selection(
                actual_tool_calls=trace[
                    "tool_calls"
                ],
                expected_tools=case[
                    "expected_tools"
                ],
            )
        )

        print("\n--- Tool Selection ---")

        print(
            "Matched:",
            tool_selection_result[
                "matched_tools"
            ],
        )

        print(
            "Missing:",
            tool_selection_result[
                "missing_tools"
            ],
        )

        print(
            "Unexpected:",
            tool_selection_result[
                "unexpected_tools"
            ],
        )

        print(
            "Coverage:",
            f"{tool_selection_result['selection_coverage']:.2%}",
        )

        print(
            "Passed:",
            tool_selection_result[
                "passed"
            ],
        )

        # --------------------------------------------------
        # 2. Tool Success
        # --------------------------------------------------

        tool_success_result = (
            evaluate_tool_success(
                tool_calls=trace[
                    "tool_calls"
                ],
            )
        )

        print("\n--- Tool Success ---")

        print(
            "Total Calls:",
            tool_success_result[
                "total_calls"
            ],
        )

        print(
            "Successful:",
            tool_success_result[
                "successful_calls"
            ],
        )

        print(
            "Failed:",
            tool_success_result[
                "failed_calls"
            ],
        )

        print(
            "Success Rate:",
            f"{tool_success_result['success_rate']:.2%}",
        )

        print(
            "Passed:",
            tool_success_result[
                "passed"
            ],
        )

        # --------------------------------------------------
        # 3. LLM Judge
        # --------------------------------------------------

        diagnosis = trace.get(
            "diagnosis"
        )

        if not diagnosis:
            print(
                "\n--- LLM Judge ---"
            )
            print(
                "[ERROR] Trace does not contain "
                "a diagnosis."
            )

            llm_judge_result = None

        else:
            if isinstance(
                diagnosis,
                dict,
            ):
                agent_answer = diagnosis.get(
                    "content",
                    "",
                )
            else:
                agent_answer = str(
                    diagnosis
                )

            evidence = build_evidence_from_trace(
                trace
            )

            print(
                "\n--- LLM Judge ---"
            )

            llm_judge_result = (
                evaluate_with_llm_judge(
                    question=case[
                        "question"
                    ],
                    agent_answer=agent_answer,
                    evidence=evidence,
                )
            )

            print(
                "Relevance:",
                llm_judge_result[
                    "relevance"
                ],
            )

            print(
                "Groundedness:",
                llm_judge_result[
                    "groundedness"
                ],
            )

            print(
                "Completeness:",
                llm_judge_result[
                    "completeness"
                ],
            )

            print(
                "Task Completion:",
                llm_judge_result[
                    "task_completion"
                ],
            )

            print(
                "Average:",
                f"{llm_judge_result['average_score']:.2f}",
            )

            print(
                "Reasoning:",
                llm_judge_result[
                    "reasoning"
                ],
            )

        # --------------------------------------------------
        # Case Result
        # --------------------------------------------------

        tool_layer_passed = (
            tool_selection_result[
                "passed"
            ]
            and tool_success_result[
                "passed"
            ]
        )

        llm_layer_passed = (
            llm_judge_result is not None
            and llm_judge_result[
                "relevance"
            ] >= 3
            and llm_judge_result[
                "groundedness"
            ] >= 3
            and llm_judge_result[
                "completeness"
            ] >= 3
            and llm_judge_result[
                "task_completion"
            ] >= 3
        )

        overall_pass = (
            tool_layer_passed
            and llm_layer_passed
        )

        print(
            "\n--- Case Result ---"
        )

        print(
            "Tool Layer:",
            "PASS"
            if tool_layer_passed
            else "FAIL",
        )

        print(
            "LLM Judge:",
            "PASS"
            if llm_layer_passed
            else "FAIL",
        )

        print(
            "Overall:",
            "PASS"
            if overall_pass
            else "FAIL",
        )

        if overall_pass:
            passed_cases += 1

    # ------------------------------------------------------
    # Summary
    # ------------------------------------------------------

    print(
        "\n========== Evaluation Summary =========="
    )

    print(
        f"Passed Cases: "
        f"{passed_cases}/{total_cases}"
    )

    if total_cases > 0:
        print(
            "Pass Rate:",
            f"{passed_cases / total_cases:.2%}",
        )
    else:
        print(
            "Pass Rate: N/A"
        )
    return (
        total_cases > 0
        and passed_cases == total_cases
    )

if __name__ == "__main__":
    main()