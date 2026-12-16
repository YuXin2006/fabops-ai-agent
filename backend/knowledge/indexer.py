import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    PointStruct,
    VectorParams,
)
from sentence_transformers import SentenceTransformer

from backend.app.config import get_settings
from backend.knowledge.chunker import load_all_documents


settings = get_settings()

QDRANT_URL = settings.qdrant_url
COLLECTION_NAME = settings.qdrant_collection

MODEL_NAME = settings.embedding_model

UPSERT_BATCH_SIZE = 64


def build_point_id(chunk: dict) -> str:
    """
    由 source + title_path + content 生成确定性 ID。

    用序号做 ID 会在文档增删时整体错位，
    这里让每个 chunk 的 ID 只取决于自身内容，
    同样的内容永远得到同样的 ID。
    """

    key = "{}\n{}\n{}".format(
        chunk["source"],
        chunk["title_path"],
        chunk["content"],
    )

    return str(uuid.uuid5(uuid.NAMESPACE_URL, key))


def rebuild_collection(
    client: QdrantClient,
    vector_size: int,
) -> None:
    """
    删除并重建 collection，保证索引结果与当前文档完全一致。

    不做删除而直接 upsert，会留下已删除文档的旧向量，
    导致检索结果里混入不存在的知识。
    """

    if client.collection_exists(COLLECTION_NAME):
        print(f"Dropping existing collection: {COLLECTION_NAME}")

        client.delete_collection(
            collection_name=COLLECTION_NAME
        )

    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(
            size=vector_size,
            distance=Distance.COSINE,
        ),
    )

    print(
        f"Created collection: {COLLECTION_NAME} "
        f"(size={vector_size}, distance=cosine)"
    )


def main() -> None:
    print("Loading embedding model...")

    model = SentenceTransformer(MODEL_NAME)

    vector_size = model.get_sentence_embedding_dimension()

    print("Loading knowledge chunks...")

    chunks = load_all_documents()

    print(f"Total chunks: {len(chunks)}")

    print("Connecting to Qdrant...")

    client = QdrantClient(
        url=QDRANT_URL,
        trust_env=False,
    )

    rebuild_collection(client, vector_size)

    points = []

    for chunk in chunks:
        content = chunk["content"]

        embed_text = f"{chunk['section']}\n{content}"

        vector = model.encode(
            embed_text,
            normalize_embeddings=True,
        ).tolist()

        point = PointStruct(
            id=build_point_id(chunk),
            vector=vector,
            payload={
                "content": content,
                "source": chunk["source"],
                "document_type": chunk["document_type"],
                "section": chunk["section"],
                "title_path": chunk["title_path"],
                "equipment_type": chunk["equipment_type"],
                "alarm_code": chunk["alarm_code"],
            },
        )

        points.append(point)

    print(f"Prepared {len(points)} Qdrant points.")

    for start in range(0, len(points), UPSERT_BATCH_SIZE):
        batch = points[start : start + UPSERT_BATCH_SIZE]

        client.upsert(
            collection_name=COLLECTION_NAME,
            points=batch,
        )

    indexed_count = client.count(
        collection_name=COLLECTION_NAME,
    ).count

    print("\n=== Indexing Complete ===")
    print(f"Collection: {COLLECTION_NAME}")
    print(f"Points indexed: {indexed_count}")
    print(f"Points expected: {len(points)}")

    if indexed_count != len(points):
        raise RuntimeError(
            "Point count mismatch after indexing: "
            f"{indexed_count} indexed, "
            f"{len(points)} expected."
        )


if __name__ == "__main__":
    main()