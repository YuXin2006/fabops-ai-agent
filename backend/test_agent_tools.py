from backend.app.llm.agent_tools import TOOLS


def main() -> None:
    print("=== Agent Tools ===")

    for tool in TOOLS:
        function = tool["function"]

        print("\n" + "=" * 60)
        print("Name:", function["name"])
        print("Description:", function["description"])
        print("Parameters:")
        print(function["parameters"])


if __name__ == "__main__":
    main()