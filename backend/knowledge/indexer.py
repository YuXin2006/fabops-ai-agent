from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct
from sentence_transformers import SentenceTransformer

from backend.app.config import get_settings
from backend.knowledge.chunker import load_all_documents


settings = get_settings()

QDRANT_URL = settings.qdrant_url
COLLECTION_NAME = settings.qdrant_collection

MODEL_NAME = settings.embedding_model


def main() -> None:
    print("Loading embedding model...")

    model = SentenceTransformer(MODEL_NAME)

    print("Loading knowledge chunks...")

    chunks = load_all_documents()

    print(f"Total chunks: {len(chunks)}")

    print("Connecting to Qdrant...")

    client = QdrantClient(
        url=QDRANT_URL,
        trust_env=False,
    )

    points = []

    for index, chunk in enumerate(chunks):

        content = chunk["content"]

        vector = model.encode(
            content,
            normalize_embeddings=True,
        ).tolist()

        point = PointStruct(
            id=index,
            vector=vector,
            payload={
                "content": content,
                "source": chunk["source"],
                "document_type": chunk["document_type"],
                "section": chunk["section"],
                "equipment_type": chunk["equipment_type"],
                "alarm_code": chunk["alarm_code"],
            },
        )

        points.append(point)

    print(f"Prepared {len(points)} Qdrant points.")

    client.upsert(
        collection_name=COLLECTION_NAME,
        points=points,
    )

    print("\n=== Indexing Complete ===")
    print(f"Collection: {COLLECTION_NAME}")
    print(f"Points indexed: {len(points)}")


if __name__ == "__main__":
    main()