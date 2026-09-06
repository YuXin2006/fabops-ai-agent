from backend.app.llm.llm_client import ask_llm


def main() -> None:
    response = ask_llm(
        "请用一句话解释什么是半导体 Fab。"
    )

    print("LLM Response:")
    print(response)


if __name__ == "__main__":
    main()