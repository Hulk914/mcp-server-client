# Custom MCP Server + LangChain Client

A small Python demo of creating a custom **Model Context Protocol (MCP)** server and consuming its tools from a **LangChain agent powered by Google Gemini**.

The server exposes `add` and `multiply`. The client discovers these tools over a local stdio connection, converts them into LangChain tools, and lets the agent call them to answer a question such as **“What is (2 + 2) * 3?”**

## What you will learn

- Expose typed Python functions as MCP tools with `FastMCP`.
- Start a local MCP server from a Python client and initialize a session.
- Adapt MCP tools with `load_mcp_tools(session)`.
- Pass the tools to `create_agent` and invoke the agent asynchronously.
- Keep the connection open until the agent finishes calling tools.

## How it works

```mermaid
sequenceDiagram
    participant User
    participant Client as Python client
    participant Server as MCP math server
    participant Agent as LangChain + Gemini
    User->>Client: Ask a math question
    Client->>Server: Launch subprocess and initialize session
    Client->>Server: Discover tool definitions
    Server-->>Client: add and multiply
    Client->>Agent: Question + adapted tools
    Agent->>Client: Request a tool call
    Client->>Server: Execute tool over stdio
    Server-->>Client: Calculation result
    Client->>Agent: Tool result
    Agent-->>User: Final answer, via client
```

MCP provides the tool discovery and execution interface. LangChain runs the agent loop, and Gemini decides which tools to call. The math functions execute locally; the question, tool definitions, and tool results are sent to Gemini through its API.

## Project structure

```text
custom-mcp-app/
|-- main.py                   # MCP client and Gemini agent
|-- servers/
|   |-- __init__.py
|   |-- math_server.py        # add and multiply tools; stdio transport
|   `-- weather_server.py     # Optional mock example; SSE transport
|-- .env.example              # Environment variable template
|-- .gitignore
|-- .python-version           # Python 3.13
|-- pyproject.toml            # Project metadata and direct dependencies
|-- uv.lock                   # Locked dependency versions
`-- README.md
```

`FastMCP` here comes from the official `mcp` Python SDK (`mcp.server.fastmcp`); a separate `fastmcp` installation is not required.

## Quick start

You need **Python 3.13+** and **[uv](https://docs.astral.sh/uv/getting-started/installation/)**. The agent also needs a [Google AI Studio API key](https://aistudio.google.com/apikey), internet access, and access to the configured Gemini model. API usage is subject to your account's quota and billing settings.

Run these commands from the repository root after cloning or downloading the project.

### 1. Install dependencies

```sh
uv sync --locked
```

This creates `.venv` and installs the versions recorded in `uv.lock`. `uv run` uses that environment automatically, so manual activation is unnecessary.

### 2. Check MCP tool discovery without an API key

```sh
uv run main.py --list-tools
```

Expected output:

```text
Available tools: add, multiply
```

The client starts and stops the math server for you. You do not need a second terminal or a listening network port. SDK diagnostic messages may also appear in the terminal.

### 3. Configure Gemini

Copy the example file if you do not already have a `.env`.

PowerShell:

```powershell
Copy-Item .env.example .env
```

macOS / Linux:

```sh
cp .env.example .env
```

Edit `.env`:

```dotenv
GOOGLE_API_KEY=your_actual_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

`GEMINI_MODEL` is configurable: choose a model available to your account if the default is unavailable. The client uses the Gemini Developer API (`vertexai=False`). Existing environment variables take precedence over `.env` values.

`.env` is excluded from Git. Commit `.env.example` with placeholders only.

### 4. Run the agent

```sh
uv run main.py
```

The default question is `What is (2 + 2) * 3?`. To ask your own:

```sh
uv run main.py "What is 7 multiplied by 8?"
```

Illustrative output for the default question:

```text
Available tools: add, multiply
Tool called: add({'a': 2, 'b': 2})
Tool called: multiply({'a': 4, 'b': 3})
Answer: The answer is 12.
```

The exact calls and final wording can vary. The client prints tool calls from the agent's message history so you can see what executed.

## The key pieces

### Define tools on the server

In `servers/math_server.py`, the decorator registers each function as an MCP tool. Type hints describe the arguments, and the docstring explains the tool to the model.

```python
@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two integers and return their sum."""
    return a + b
```

`mcp.run(transport="stdio")` serves requests over the subprocess's stdin and stdout. Keep server logging on stderr; stdout carries MCP messages.

### Discover and adapt tools on the client

```python
await session.initialize()
tools = await load_mcp_tools(session)
agent = create_agent(model=llm, tools=tools)
result = await agent.ainvoke({"messages": [HumanMessage(content=question)]})
```

`session.list_tools()` returns MCP metadata (`ListToolsResult`). `load_mcp_tools(session)` wraps those definitions as callable LangChain tools accepted by `create_agent`.

All four steps belong inside the open `ClientSession` context. The client uses `sys.executable` and a path relative to `main.py`, so the server uses the same Python environment and has no machine-specific path.

## Try extending it

Add another typed function decorated with `@mcp.tool()` in `servers/math_server.py`, then rerun `uv run main.py --list-tools`. The client discovers the new tool without a hardcoded tool list.

For example, a `subtract(a: int, b: int) -> int` tool would fit the existing demo. Restart the client after changing the server.

### Optional weather example

`servers/weather_server.py` is a separate **mock** server returning fixed sample weather for any location. It does not fetch live forecasts and is not connected to `main.py`.

It retains an SSE transport example. To run it separately:

```sh
uv run python servers/weather_server.py
```

This starts a long-running server; stop it with `Ctrl+C`. The main client connects only to the stdio math server. Consuming the weather server requires a separate HTTP/SSE client configuration. For a new remote server, consult the MCP SDK's Streamable HTTP examples.

## Local checks

```sh
uv sync --locked
uv run main.py --list-tools
uv run isort --check-only main.py servers
```

These check the locked environment, MCP discovery, and import ordering without calling Gemini. `isort` is a development dependency installed by the default `uv sync`.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| `source` is not recognized in PowerShell | Use `uv run` directly, or activate with `.\.venv\Scripts\Activate.ps1`. |
| An import is unresolved in the editor | Run `uv sync --locked` and select this project's `.venv` Python interpreter. |
| `create_agent` rejects `ListToolsResult` | Use `await load_mcp_tools(session)` instead of `await session.list_tools()`. |
| Missing API key | Set `GOOGLE_API_KEY` in the root `.env`. Tool discovery with `--list-tools` does not need it. |
| Model not found or access denied | Set `GEMINI_MODEL` to a model supported by your account and check the API key's permissions. |
| Quota or rate-limit error | Check your Gemini account quota and billing, then retry when allowed. |
| Server import errors when using plain `python` | Use `uv run main.py` to select the project's installed dependencies. |

This is an educational local demo: integer math tools, a single question per run, and no persistent conversation or deployment setup.

## References

- [Official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [LangChain MCP adapters](https://github.com/langchain-ai/langchain-mcp-adapters)
- [`load_mcp_tools` API reference](https://reference.langchain.com/python/langchain-mcp-adapters/tools/load_mcp_tools)
- [LangChain Gemini integration](https://docs.langchain.com/oss/python/integrations/chat/google_generative_ai)
- [uv project guide](https://docs.astral.sh/uv/guides/projects/)
