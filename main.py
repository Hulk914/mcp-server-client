"""Discover a local MCP server's tools and use them in a Gemini agent."""

import argparse
import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_mcp_adapters.tools import load_mcp_tools
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PROJECT_ROOT = Path(__file__).resolve().parent


async def main(question: str, list_tools: bool = False) -> None:
    load_dotenv(PROJECT_ROOT / ".env")
    if not list_tools and not os.getenv("GOOGLE_API_KEY"):
        raise SystemExit(
            "Set GOOGLE_API_KEY in .env, or try: uv run main.py --list-tools"
        )

    # Launch the server with the same Python environment as this client.
    stdio_server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(PROJECT_ROOT / "servers" / "math_server.py")],
    )
    async with stdio_client(stdio_server_params) as (read, write):
        async with ClientSession(read_stream=read, write_stream=write) as session:
            await session.initialize()
            # Adapt MCP tool definitions into callable LangChain tools.
            tools = await load_mcp_tools(session)
            print("Available tools:", ", ".join(tool.name for tool in tools))
            if list_tools:
                return

            llm = ChatGoogleGenerativeAI(
                temperature=0,
                model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                vertexai=False,
            )
            agent = create_agent(
                model=llm,
                tools=tools,
                system_prompt="Use the available math tools for arithmetic calculations.",
            )
            # Tool calls must finish while the MCP session is still open.
            result = await agent.ainvoke(
                {"messages": [HumanMessage(content=question)]}
            )
            for message in result["messages"]:
                for call in getattr(message, "tool_calls", []):
                    print(f"Tool called: {call['name']}({call['args']})")
            print("Answer:", result["messages"][-1].content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "question", nargs="?", default="What is (2 + 2) * 3?"
    )
    parser.add_argument(
        "--list-tools", action="store_true", help="Discover tools without calling Gemini."
    )
    args = parser.parse_args()
    asyncio.run(main(args.question, args.list_tools))
