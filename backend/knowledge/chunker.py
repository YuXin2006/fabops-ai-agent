from pathlib import Path
import re


KNOWLEDGE_DIR = Path(__file__).parent


def extract_document_metadata(content: str) -> dict:
    equipment_match = re.search(
        r"(?:\*\*)?Equipment Type:(?:\*\*)?\s*(.+)",
        content,
    )

    alarm_match = re.search(
        r"(?:\*\*)?Alarm Code:(?:\*\*)?\s*(.+)",
        content,
    )

    return {
        "equipment_type": (
            equipment_match.group(1).strip()
            if equipment_match
            else None
        ),
        "alarm_code": (
            alarm_match.group(1).strip()
            if alarm_match
            else None
        ),
    }

def chunk_markdown(file_path: Path) -> list[dict]:
    content = file_path.read_text(encoding="utf-8")

    sections = re.split(
        r"(?m)^##\s+(.+)$",
        content,
    )

    chunks = []

    # sections[0] 是第一个 ## 标题之前的内容
    intro = sections[0].strip()
    
    
    metadata = extract_document_metadata(content)
    
    
    if intro:
        chunks.append(
            {
                "content": intro,
                "source": file_path.name,
                "document_type": file_path.parent.name,
                "section": "Introduction",
                "equipment_type": metadata["equipment_type"],
                "alarm_code": metadata["alarm_code"],
            }
        )

    # 后面的内容按照：
    # [section_title, section_content, section_title, section_content...]
    for i in range(1, len(sections), 2):
        section_title = sections[i].strip()
        section_content = sections[i + 1].strip()

        if not section_content:
            continue

        chunks.append(
            {
                "content": section_content,
                "source": file_path.name,
                "document_type": file_path.parent.name,
                "section": section_title,
                "equipment_type": metadata["equipment_type"],
                "alarm_code": metadata["alarm_code"],
            }
        )

    return chunks


def load_all_documents() -> list[dict]:
    chunks = []

    for file_path in KNOWLEDGE_DIR.rglob("*.md"):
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
        print("Equipment Type:", chunk["equipment_type"])
        print("Alarm Code:", chunk["alarm_code"])
        print("Content:")
        print(chunk["content"])


if __name__ == "__main__":
    main()