from backend.app.llm.llm_client import client


EMBEDDING_MODEL = "BAAI/bge-m3"


def main() -> None:
    texts = [
        "E2034 表示 Chamber Pressure Abnormal。",
        "真空泵性能下降可能导致 Chamber Pressure 持续升高。",
        "压力传感器漂移可能导致压力测量出现偏差。",
        "排气阀异常可能降低腔体排气能力。",
    ]

    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=texts,
    )

    print("=== Embedding Result ===")
    print("模型:", EMBEDDING_MODEL)
    print("文本数量:", len(response.data))

    for item in response.data:
        vector = item.embedding

        print("\nIndex:", item.index)
        print("Vector Dimension:", len(vector))
        print("Vector 前 10 个值:", vector[:10])


if __name__ == "__main__":
    main()