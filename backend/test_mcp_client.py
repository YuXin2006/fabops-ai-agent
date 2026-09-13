import asyncio
import sys

from mcp import Client, StdioServerParameters


PROJECT_ROOT = r"C:\Users\YuXin\Desktop\fabops-ai-agent"


async def main() -> None:
    print(
        "\n========== MCP Client Start =========="
    )

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[
            "-m",
            "backend.mcp_server",
        ],
        cwd=PROJECT_ROOT,
    )

    async with Client(server_params) as client:
        print(
            "\n========== "
            "Connected to MCP Server "
            "=========="
        )

        print(
            f"Server Info: "
            f"{client.server_info}"
        )

        print(
            f"Protocol Version: "
            f"{client.protocol_version}"
        )

        print(
            f"Server Capabilities: "
            f"{client.server_capabilities}"
        )

        print(
            "\n========== "
            "Available Tools "
            "=========="
        )

        tools_result = await client.list_tools()

        for tool in tools_result.tools:
            print(
                f"- {tool.name}: "
                f"{tool.description}"
            )

        print(
            "\n========== "
            "Call Tool "
            "=========="
        )

        result = await client.call_tool(
            "get_equipment_status",
            {
                "equipment_name": "ETCH_01",
            },
        )

        print(
            "\n========== "
            "Tool Result "
            "=========="
        )

        print(
            result.structured_content
        )


if __name__ == "__main__":
    asyncio.run(main())