from pathlib import Path
import re


KNOWLEDGE_DIR = Path(__file__).parent

HEADING_PATTERN = re.compile(
    r"(?m)^(#{1,6})\s+(.+?)\s*$"
)

GENERIC_EQUIPMENT_MARKERS = {"all", "any"}
GENERIC_ALARM_MARKERS = {"none", "n/a"}

REQUIRED_METADATA_FIELDS = (
    "Equipment Type",
    "Alarm Code",
)


def _read_metadata_line(
    content: str,
    label: str,
) -> str | None:
    """
    读取形如 `Label: value` 的一行元数据。

    返回 None 表示该行不存在或值为空，
    两者都属于「未声明」。
    """

    match = re.search(
        rf"(?m)^(?:\*\*)?{label}:(?:\*\*)?\s*(.+?)\s*$",
        content,
    )

    if match is None:
        return None

    value = match.group(1).strip()

    return value or None


def _normalize_metadata_value(
    value: str | None,
    generic_markers: set[str],
) -> str | None:
    """
    把显式声明的通用值折叠为 None。

    payload 中的 None 表示「不限定」，
    与 retrieve 的 IsEmptyCondition 过滤语义一致。
    """

    if value is None:
        return None

    if value.lower() in generic_markers:
        return None

    return value


def extract_document_metadata(content: str) -> dict:
    equipment_raw = _read_metadata_line(
        content, "Equipment Type",
    )

    alarm_raw = _read_metadata_line(
        content, "Alarm Code",
    )

    return {
        "equipment_type": _normalize_metadata_value(
            equipment_raw,
            GENERIC_EQUIPMENT_MARKERS,
        ),
        "alarm_code": _normalize_metadata_value(
            alarm_raw,
            GENERIC_ALARM_MARKERS,
        ),
    }


def validate_document_metadata(content: str) -> list[str]:
    """
    返回该文档缺失的必填元数据字段。

    只检查「是否声明」，不检查取值是否合法，
    因为 ALL / NONE 也是合法的显式声明。
    """

    problems = []

    for label in REQUIRED_METADATA_FIELDS:
        if _read_metadata_line(content, label) is None:
            problems.append(f"missing '{label}:'")

    return problems


def collect_metadata_problems() -> list[str]:
    """
    扫描全部文档，收集所有元数据问题。

    一次性返回全部问题而非遇到第一个就退出，
    便于作者一轮改完。
    """

    problems = []

    for file_path in sorted(KNOWLEDGE_DIR.rglob("*.md")):
        content = file_path.read_text(encoding="utf-8")

        issues = validate_document_metadata(content)

        if not issues:
            continue

        relative = file_path.relative_to(KNOWLEDGE_DIR)

        problems.append(f"{relative}: " + ", ".join(issues))

    return problems


def chunk_markdown(file_path: Path) -> list[dict]:
    """
    按 Markdown 标题层级切分文档。

    标题栈维护完整的层级路径，
    每个 chunk 记录自身的叶子标题与完整标题路径。

    只有标题、没有正文的块会被丢弃，
    避免标题行被单独编码成一条高分噪声。
    """

    content = file_path.read_text(encoding="utf-8")

    metadata = extract_document_metadata(content)

    heading_stack: list[tuple[int, str]] = []
    buffer: list[str] = []
    chunks: list[dict] = []

    def flush() -> None:
        body = "\n".join(buffer).strip()

        buffer.clear()

        if not body or not heading_stack:
            return

        titles = [
            title
            for _, title in heading_stack
        ]

        chunks.append(
            {
                "content": body,
                "source": file_path.name,
                "document_type": file_path.parent.name,
                "section": titles[-1],
                "title_path": " > ".join(titles),
                "equipment_type": metadata["equipment_type"],
                "alarm_code": metadata["alarm_code"],
            }
        )

    for line in content.splitlines():
        heading = HEADING_PATTERN.match(line)

        if heading is None:
            buffer.append(line)

            continue

        flush()

        level = len(heading.group(1))
        title = heading.group(2).strip()

        while heading_stack and heading_stack[-1][0] >= level:
            heading_stack.pop()

        heading_stack.append((level, title))

    flush()

    return chunks


def load_all_documents() -> list[dict]:
    """
    加载全部文档的 chunk。

    元数据缺失时打印报告并抛出异常，
    不返回任何 chunk，避免不合格数据进入向量库。
    """

    problems = collect_metadata_problems()

    if problems:
        print("=== Metadata Validation Failed ===")
        print(
            "Required lines: "
            + " / ".join(
                f"'{field}:'"
                for field in REQUIRED_METADATA_FIELDS
            )
        )
        print(
            "Declare a generic document explicitly "
            "with 'Equipment Type: ALL' / 'Alarm Code: NONE'."
        )
        print()

        for problem in problems:
            print(f"  - {problem}")

        raise RuntimeError(
            f"{len(problems)} document(s) missing required "
            "metadata; nothing was indexed."
        )

    chunks = []

    for file_path in sorted(KNOWLEDGE_DIR.rglob("*.md")):
        chunks.extend(chunk_markdown(file_path))

    return chunks


def main() -> None:
    chunks = load_all_documents()

    print("=== Knowledge Chunks ===")
    print("Total chunks:", len(chunks))

    for index, chunk in enumerate(chunks):
        print("\n" + "=" * 60)
        print("Chunk:", index)
        print("Source:", chunk["source"])
        print("Type:", chunk["document_type"])
        print("Section:", chunk["section"])
        print("Title Path:", chunk["title_path"])
        print("Equipment Type:", chunk["equipment_type"])
        print("Alarm Code:", chunk["alarm_code"])
        print("Content:")
        print(chunk["content"])


if __name__ == "__main__":
    main()