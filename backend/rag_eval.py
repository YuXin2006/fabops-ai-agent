from backend.app.knowledge.retriever import retrieve


EVALUATION_CASES = [
    {
        "query": "为什么 ETCH_01 的 Chamber Pressure 一直升高？",
        "expected_sources": [
            "case_001_e2034_vacuum_pump.md",
            "etch_pressure_sop.md",
        ],
    },
    {
        "query": "E2034 通常是什么问题？",
        "expected_sources": [
            "etch_pressure_sop.md",
            "case_001_e2034_vacuum_pump.md",
        ],
    },
    {
        "query": "压力传感器漂移有什么表现？",
        "expected_sources": [
            "case_002_e2034_pressure_sensor.md",
        ],
    },
    {
        "query": "真空泵性能下降会造成什么现象？",
        "expected_sources": [
            "vacuum_pump_maintenance.md",
            "case_001_e2034_vacuum_pump.md",
        ],
    },
]


def evaluate(top_k: int = 3) -> None:
    total = len(EVALUATION_CASES)
    passed = 0

    print("=== RAG Evaluation ===")
    print(f"Total cases: {total}")

    for index, case in enumerate(EVALUATION_CASES, start=1):
        query = case["query"]
        expected_sources = set(case["expected_sources"])

        results = retrieve(
            query=query,
            top_k=top_k,
        )

        retrieved_sources = {
            result["source"]
            for result in results
        }

        hit = bool(
            expected_sources.intersection(retrieved_sources)
        )

        if hit:
            passed += 1

        print("\n" + "=" * 60)
        print(f"Case {index}")
        print(f"Query: {query}")
        print(f"Expected: {sorted(expected_sources)}")
        print(f"Retrieved: {sorted(retrieved_sources)}")
        print(f"Result: {'PASS' if hit else 'FAIL'}")

    recall = passed / total

    print("\n" + "=" * 60)
    print("=== Evaluation Summary ===")
    print(f"Passed: {passed}/{total}")
    print(f"Recall@{top_k}: {recall:.2%}")


if __name__ == "__main__":
    evaluate(top_k=3)