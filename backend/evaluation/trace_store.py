import json
from pathlib import Path
from typing import Any


TRACE_DIR = (
    Path(__file__).resolve().parents[1]
    / "evaluation"
    / "traces"
)


def save_trace(
    trace: dict[str, Any],
) -> Path:
    """
    把最终 Trace 写入 JSON 文件。
    """

    TRACE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    trace_path = (
        TRACE_DIR
        / f"{trace['case_id']}.json"
    )

    with trace_path.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            trace,
            file,
            ensure_ascii=False,
            indent=2,
        )

    return trace_path


def load_trace(
    case_id: str,
) -> dict[str, Any]:
    """
    按 case_id 读取已保存的 Trace。
    """

    trace_path = (
        TRACE_DIR
        / f"{case_id}.json"
    )

    with trace_path.open(
        "r",
        encoding="utf-8",
    ) as file:
        return json.load(file)