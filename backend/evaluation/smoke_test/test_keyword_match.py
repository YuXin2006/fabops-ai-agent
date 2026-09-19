def contains_any(
    text: str,
    keywords: list[str],
) -> bool:
    normalized_text = text.lower()

    return any(
        keyword.lower() in normalized_text
        for keyword in keywords
    )


def main() -> None:
    answer = """
    The chamber pressure is increasing.
    Pump current is also increasing.
    E2034 appears repeatedly.
    The most likely issue is degradation
    of the vacuum pump.
    """

    keywords = [
        "vacuum pump",
        "pressure",
        "pump current",
        "E2034",
    ]

    result = contains_any(
        answer,
        keywords,
    )

    print("Smoke Test Result:", result)


if __name__ == "__main__":
    main()