from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams


QDRANT_URL = "http://127.0.0.1:6333"
COLLECTION_NAME = "fabops_knowledge"
VECTOR_SIZE = 1024


def main() -> None:
    client = QdrantClient(
    url=QDRANT_URL,
    trust_env=False,
)

    collections = client.get_collections()

    collection_names = {
        collection.name
        for collection in collections.collections
    }

    if COLLECTION_NAME in collection_names:
        print(f"Collection '{COLLECTION_NAME}' already exists.")
    else:
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=VECTOR_SIZE,
                distance=Distance.COSINE,
            ),
        )

        print(f"Collection '{COLLECTION_NAME}' created.")

    collection_info = client.get_collection(
        collection_name=COLLECTION_NAME
    )

    print("\n=== Collection Info ===")
    print("Collection:", COLLECTION_NAME)
    print("Vector size:", collection_info.config.params.vectors.size)
    print("Distance:", collection_info.config.params.vectors.distance)
    
    points, _ = client.scroll(
    collection_name=COLLECTION_NAME,
    limit=5,
    with_payload=True,
    with_vectors=False,
    )

    print("\n=== Payload Test ===")

    for point in points:
        print("\n" + "=" * 60)
        print("ID:", point.id)
        print("Payload:", point.payload)

if __name__ == "__main__":
    main()