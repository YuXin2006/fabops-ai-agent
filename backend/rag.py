from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import FieldCondition, Filter, MatchValue

QDRANT_URL = "http://127.0.0.1:6333"
COLLECTION_NAME = "fabops_knowledge"
MODEL_NAME = "BAAI/bge-m3"


def create_embedding_model() -> SentenceTransformer:
    """Create the embedding model used for knowledge retrieval."""
    return SentenceTransformer(MODEL_NAME)


def search_knowledge(
    query: str,
    top_k: int = 3,
    equipment_type: str | None = None,
    alarm_code: str | None = None,
) -> list[dict]:
    """
    Search the most relevant knowledge chunks for a user query.
    """

    model = create_embedding_model()

    query_vector = model.encode(
        query,
        normalize_embeddings=True,
    ).tolist()

    client = QdrantClient(
        url=QDRANT_URL,
        trust_env=False,
    )
    query_filter = None
    conditions = []

    if equipment_type:
        conditions.append(
            FieldCondition(
                key="equipment_type",
                match=MatchValue(value=equipment_type),
            )
        )

    if alarm_code:
        conditions.append(
            FieldCondition(
                key="alarm_code",
                match=MatchValue(value=alarm_code),
            )
        )

    if conditions:
        query_filter = Filter(must=conditions)
    
    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        query_filter=query_filter,
        limit=top_k,
    ).points

    knowledge = []

    for result in results:
        knowledge.append(
            {
                "score": result.score,
                "content": result.payload.get("content"),
                "source": result.payload.get("source"),
                "document_type": result.payload.get("document_type"),
                "section": result.payload.get("section"),
                "equipment_type": result.payload.get("equipment_type"),
                "alarm_code": result.payload.get("alarm_code"),
            }
        )

    return knowledge


def main() -> None:
    query = "为什么 ETCH_01 的 Chamber Pressure 一直升高？"

    print("=== RAG Search ===")
    print(f"Query: {query}")

    results = search_knowledge(
        query,
        top_k=3,
        equipment_type="ETCH",
        #alarm_code="E2034",
    )

    for index, result in enumerate(results, start=1):
        print("\n" + "=" * 60)
        print(f"Rank: {index}")
        print(f"Score: {result['score']:.4f}")
        print(f"Source: {result['source']}")
        print(f"Type: {result['document_type']}")
        print(f"Section: {result['section']}")
        print(f"Equipment Type: {result['equipment_type']}")
        print(f"Alarm Code: {result['alarm_code']}")
        print("Content:")
        print(result["content"])


if __name__ == "__main__":
    main()