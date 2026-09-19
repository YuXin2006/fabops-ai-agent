from typing import Any


def evaluate_tool_selection(
    actual_tool_calls: list[dict[str, Any]],
    expected_tools: list[str],
) -> dict[str, Any]:
    actual_tools = {
        tool_call.get("name")
        for tool_call in actual_tool_calls
        if tool_call.get("name")
    }

    expected_tool_set = set(expected_tools)

    missing_tools = sorted(
        expected_tool_set - actual_tools
    )

    unexpected_tools = sorted(
        actual_tools - expected_tool_set
    )

    matched_tools = sorted(
        actual_tools & expected_tool_set
    )

    required_total = len(expected_tool_set)

    selection_coverage = (
        len(matched_tools) / required_total
        if required_total > 0
        else 1.0
    )

    return {
        "matched_tools": matched_tools,
        "missing_tools": missing_tools,
        "unexpected_tools": unexpected_tools,
        "selection_coverage": selection_coverage,
        "passed": len(missing_tools) == 0,
    }


def evaluate_tool_success(
    tool_calls: list[dict[str, Any]],
) -> dict[str, Any]:
    total = len(tool_calls)

    successful = sum(
        1
        for tool_call in tool_calls
        if tool_call.get("success") is True
    )

    failed = total - successful

    success_rate = (
        successful / total
        if total > 0
        else 1.0
    )

    return {
        "total_calls": total,
        "successful_calls": successful,
        "failed_calls": failed,
        "success_rate": success_rate,
        "passed": failed == 0,
    }