"""Optional mock weather server over SSE; not used by the main demo."""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Weather")


@mcp.tool()
async def get_weather(location: str) -> str:
    """Return fixed sample weather for a location, not a live forecast."""
    return f"Demo weather for {location}: sunny, 25 C (mock data)."


if __name__ == "__main__":
    mcp.run(transport="sse")
