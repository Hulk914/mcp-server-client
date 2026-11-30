"""Expose two typed Python functions as MCP tools over stdio."""
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Math")


@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two integers and return their sum."""
    return a + b


@mcp.tool()
def multiply(a: int, b: int) -> int:
    """Multiply two integers and return their product."""
    return a * b


if __name__ == "__main__":
    mcp.run(transport="stdio")
