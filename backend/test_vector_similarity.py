from backend.app.llm.llm_client import client


EMBEDDING_MODEL = "BAAI/bge-m3"


KNOWLEDGE = [
    "E2034 表示 Chamber Pressure Abnormal。",
    "真空泵性能下降可能导致 Chamber Pressure 持续升高。",
    "压力传感器漂移可能导致压力测量出现偏差。",
    "排气阀异常可能降低腔体排气能力。",
]


QUERY = "为什么 ETCH_01 的 Chamber Pressure 一直升高？"


def cosine_similarity(vector_a: list[float], vector_b: list[float]) -> float:
    dot_product = sum(
        a * b
        for a, b in zip(vector_a, vector_b)
    )

    norm_a = sum(a * a for a in vector_a) ** 0.5
    norm_b = sum(b * b for b in vector_b) ** 0.5

    if norm_a == 0 or norm_b == 0:
        raise ValueError("Vector norm cannot be zero.")

    return dot_product / (norm_a * norm_b)


def main() -> None:
    texts = [QUERY] + KNOWLEDGE

    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=texts,
    )

    embeddings = {
        item.index: item.embedding
        for item in response.data
    }

    query_vector = embeddings[0]

    results = []

    for index, knowledge in enumerate(KNOWLEDGE, start=1):
        score = cosine_similarity(
            query_vector,
            embeddings[index],
        )

        results.append(
            {
                "score": score,
                "knowledge": knowledge,
            }
        )

    results.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    print("=== Query ===")
    print(QUERY)

    print("\n=== Vector Search Result ===")

    for rank, result in enumerate(results, start=1):
        print(f"\nRank {rank}")
        print(f"Similarity: {result['score']:.4f}")
        print(f"Knowledge: {result['knowledge']}")


if __name__ == "__main__":
    main()