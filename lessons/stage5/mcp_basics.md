# MCP: hosts, clients and servers

> **Before you start.** This stage builds on Stage 4: your server ships with the `check_sql` guard and the `prepare` session settings ready-made, so finish that stage first if you have not. The `mcp_client` and `mcp_agent` live checks start your `mcp_server.py` as a real process, and that process opens Snowflake itself with `[learn]` (or whatever `SNOWFLAKE_CONNECTION` names), switches to `LEARN_READER` and queries `LEARN_SNOWFLAKE.RAW`. So the tables from Stage 3 of the Snowflake course and the role from its Stage 2 must exist; `uv run snowflake-learn catch-up 3` from the `snowflake` folder creates them.

In Stages 2 to 4 your tools lived inside your script. `run_sql` and `describe_table` were Python functions, `TOOLS` described them to Claude, and only your own loop could call them. If you wanted the same Snowflake tools in Claude Code or Cursor, you would have to write them again for each.

The **Model Context Protocol (MCP)** fixes that. A tool becomes a small program of its own, an MCP server, and any application that speaks MCP can list its tools and call them. You write the Snowflake tools, and the guard around them, once.

## Hosts, clients and servers

MCP has three parts. The docs put it this way: "an MCP host — an AI application like Claude Code or Claude Desktop — establishes connections to one or more MCP servers. The MCP host accomplishes this by creating one MCP client for each MCP server" ([architecture](https://modelcontextprotocol.io/docs/learn/architecture)).

| Part | What it is | In this stage |
|---|---|---|
| Host | The AI application the person uses. It talks to the model and decides which tools to offer. | Claude Code, Cursor, or your own `mcp_agent.py` |
| Client | One connection from the host to one server. | A `ClientSession` in your code |
| Server | A program that offers tools (and maybe resources and prompts). | Your `mcp_server.py` |

The host is the part that holds the model. The server never sees the conversation: it gets a tool name and arguments, runs the tool and sends back a result. That split matters for safety, as you will see below.

![The host (Claude Code, Cursor or mcp_agent.py) holds Claude, the conversation and one ClientSession per server. Over stdio it sends tools/call with only {"name": "run_sql", "arguments": {"sql": "SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"}} to mcp_server.py, whose MCPServer("learn-snowflake") offers describe_table and run_sql and never sees the conversation. The result comes back on stdout as text content holding {"columns": ["N"], "rows": [[99]]} and is_error False.](../../images/stage5/mcp_basics/host_client_server.png)

## Tools, resources and prompts

A server can offer three kinds of things, which the docs call primitives ([architecture](https://modelcontextprotocol.io/docs/learn/architecture)):

- **Tools**: "executable functions that AI applications can invoke to perform actions", such as a database query. The model decides when to call them.
- **Resources**: "data sources that provide contextual information", such as a file or a table's schema. The host reads them; they do not run anything.
- **Prompts**: "reusable templates that help structure interactions with language models", such as a few-shot example.

Each has a method to list what is there (`tools/list`, `resources/list`, `prompts/list`) and one to use it (`tools/call`, `resources/read`, `prompts/get`). Your server offers two tools and nothing else, which is also all that the Snowflake-managed MCP server supports: it "doesn't support ... resources, prompts, roots, and sampling" ([Snowflake-managed MCP server](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp)).

## Two transports: stdio and Streamable HTTP

The messages are JSON-RPC 2.0. How they travel is the transport, and MCP has two ([architecture](https://modelcontextprotocol.io/docs/learn/architecture)):

- **stdio**: the host starts the server as a child process and writes requests to its standard input; the server answers on its standard output. Local, one client per server, nothing to deploy. This is what you build.
- **Streamable HTTP**: the server runs as a web service and clients POST to a URL. Remote, many clients, with HTTP authentication such as OAuth or a bearer token. The Snowflake-managed MCP server is one of these.

One rule follows from stdio: standard output belongs to the protocol. A `print()` in a stdio server writes into the middle of the JSON-RPC stream and breaks the connection. Log to standard error instead, which is what the SDK's own logging does.

You can switch the same server to HTTP with `mcp.run(transport="streamable-http")`, which serves it at `http://localhost:8000/mcp` ([Python SDK README](https://github.com/modelcontextprotocol/python-sdk)). This course stays on stdio.

### Connecting

A client and server agree on a protocol version before they talk. Up to revision `2025-11-25` that is an `initialize` handshake at the start of the session, which `ClientSession.initialize()` sends for you. The newest revision, `2026-07-28`, makes every request carry its own version and capabilities and adds an optional `server/discover` request instead ([architecture](https://modelcontextprotocol.io/docs/learn/architecture)). The Python SDK speaks both, and Snowflake's server supports `2025-11-25`, so the handshake is what you will meet in practice.

## A server in Python

The course uses the official [MCP Python SDK](https://py.sdk.modelcontextprotocol.io/), version 2. Its server class is `MCPServer`. Older tutorials, written for version 1, call the same class `FastMCP` and import it from `mcp.server.fastmcp`; in version 2 that import fails, and the class is "renamed to `MCPServer`" ([migration guide](https://py.sdk.modelcontextprotocol.io/migration/)).

```python
from mcp.server import MCPServer

mcp = MCPServer("learn-snowflake")


@mcp.tool()
def describe_table(table: str) -> dict:
    """Get the column names and types of one Snowflake table."""
    ...


if __name__ == "__main__":
    mcp.run()
```

`@mcp.tool()` does the work you did by hand in Stage 2. The function name becomes the tool name, the type hints become the input schema (`table: str` turns into `{"type": "object", "properties": {"table": {"type": "string"}}, "required": ["table"]}`), and the docstring becomes the description Claude reads. The SDK README says it plainly: "no JSON Schema (`a: int, b: int` _is_ the schema)" ([Python SDK README](https://github.com/modelcontextprotocol/python-sdk)). A `dict` you return goes back as JSON text. `mcp.run()` with no arguments serves over stdio.

### Errors a client can read

What happens when a tool raises depends on what it raises ([the client](https://py.sdk.modelcontextprotocol.io/client/), [migration guide](https://py.sdk.modelcontextprotocol.io/migration/)):

| The tool raises | The client gets |
|---|---|
| `ToolError("Query blocked: ...")` | A normal result with `is_error=True` and the text `Error executing tool run_sql: Query blocked: ...` |
| Any other exception, such as `ValueError` | A result with `is_error=True` and only the text `Error executing tool run_sql` |
| `MCPError` | No result: a JSON-RPC error, which the client raises as an exception |

So a tool failure is part of the conversation, not a crash: the session stays open and the next call works. But only `ToolError` carries your words through. A plain exception is treated as a crash in the server: the SDK logs the traceback on the server side, and "nothing from the original reaches the client" (the `UnexpectedToolError` docstring in `mcp/server/mcpserver/exceptions.py`). For a blocked query, Claude needs the reason to rewrite it, so your tools raise `ToolError` with the guard's reason, and catch Snowflake's errors to raise them again as `ToolError` with Snowflake's text. Import it with `from mcp.server.mcpserver.exceptions import ToolError`.

In Python the flag is `result.is_error`. On the wire it is `isError`, and that is the name you will see in the specification and in JSON, but the Python object has no `isError` attribute.

### Open Snowflake late, and once

A host such as Claude Code starts its configured servers when a session starts, and lists their tools before anyone asks a question. If your server connected to Snowflake at import time, every editor launch would open a session, and a server with a broken connection could not even list its tools. So `get_conn()` opens the connection on the first tool call, runs `prepare(conn)` on it (`USE ROLE LEARN_READER`, `USE SECONDARY ROLES NONE`, `USE WAREHOUSE LEARN_WH`, a 30-second timeout and the query tag `learn-mcp`) and keeps it in `_conn` for the life of the process. A stdio server serves one client, so one connection is enough.

The tag is different from Stage 4's `learn-agent` on purpose: in query history, `QUERY_TAG = 'learn-mcp'` shows exactly what came through MCP, whichever host sent it.

## The guard belongs in the server

In Stage 4 your loop checked Claude's SQL before running it. With MCP, the loop is someone else's: Claude Code, Cursor, or a host you have never seen. None of them knows about `check_sql`, and you cannot rely on them to ask before they call. The only code that runs on every call is the server's. So `run_sql` checks the SQL itself, and so does `describe_table`, because the table name it receives goes straight into `DESCRIBE TABLE {table}`: a "table name" of `X; DROP TABLE Y` is SQL too.

The other layers move with it. The server's own session is `LEARN_READER` with secondary roles off, whatever login `[learn]` uses, so even a statement the guard misses cannot write.

## A client in Python

Your own code can be a host too. The low-level pieces are `StdioServerParameters`, `stdio_client` and `ClientSession`:

```python
import asyncio
import os

from mcp import ClientSession, StdioServerParameters, stdio_client


async def count_tools(command: list[str]) -> int:
    params = StdioServerParameters(command=command[0], args=command[1:], env=dict(os.environ))
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
    return len(listed.tools)


print(asyncio.run(count_tools(["python", "exercises/stage5/mcp_server.py"])))
```

`stdio_client` starts the process and hands back two streams; `ClientSession` speaks MCP over them. `session.call_tool(name, arguments)` returns a result with `.content`, a list of blocks such as `{"type": "text", "text": ...}`, and `.is_error`.

Pass `env=dict(os.environ)`. Without it, `stdio_client` starts the server with only the variables it considers "safe to inherit", such as `HOME`, `PATH` and `USER` (see `get_default_environment` in the SDK's `mcp/client/stdio.py`), and your server would not see `SNOWFLAKE_CONNECTION`. The small default is deliberate: a full copy also hands the server your `ANTHROPIC_API_KEY` and anything else in your shell. That is fine for a server you wrote. For someone else's server, pass only the variables it needs.

The SDK is async, so the course wraps each call in `asyncio.run()`, which gives the rest of your code plain functions. The SDK also has a higher-level `Client` class that does the start-up in one line; the ready-made `list_tool_names()` uses it to connect to `mcp` in memory, without a process. The exercises use `ClientSession` because it shows each step.

## What the checks cost

None of the three checks in this lesson's two exercises calls Claude. The `mcp_server` live check connects to your server in memory and lists its tools: no process, no Snowflake. The `mcp_client` live check starts your server and runs one `SELECT COUNT(*)`, plus the five session settings and two read-backs from `prepare`, which use a few seconds of `LEARN_WH` from your trial credits.

## Common pitfalls

- **Raising `ValueError` for a blocked query.** The client sees only `Error executing tool run_sql`, and Claude cannot tell why. Raise `ToolError`.
- **Connecting at import time.** The server would open Snowflake whenever a host starts it, even to list tools. Connect in `get_conn()`.
- **Forgetting `@mcp.tool()`.** The function exists but the server does not offer it: `tools/list` comes back without it and a call gets `Unknown tool: run_sql`.
- **Printing to standard output.** In a stdio server that corrupts the protocol stream.
- **Dropping the environment.** Without `env=dict(os.environ)` the server starts without `SNOWFLAKE_CONNECTION`.
- **Guarding only `run_sql`.** `describe_table` builds SQL from its argument, so it needs the guard too.

## Walkthrough

![A call goes from the host through the MCP client (ClientSession) and stdio into mcp_server.py. There run_sql(sql) calls check_sql(sql) first; if it is ok, get_conn() opens Snowflake on the first call, runs prepare and keeps the same _conn, and the query runs on LEARN_SNOWFLAKE.RAW as LEARN_READER with secondary roles NONE, warehouse LEARN_WH, a 30-second timeout and the query tag 'learn-mcp'. If it is blocked, the tool raises ToolError(f"Query blocked: {reason}") and the client gets is_error=True with "Error executing tool run_sql: Query blocked: first word DELETE is not allowed: ...".](../../images/stage5/mcp_server/server_chain.png)

1. Open `exercises/stage5/mcp_server.py`. `mcp`, `check_sql`, `prepare`, `query`, `describe` and `list_tool_names` are ready-made. Write `get_conn`, then put `@mcp.tool()` on `run_sql` and `describe_table` and fill them in. Press `v`. The fixed check connects to your server in memory with a fake connection, calls both tools with allowed, blocked and failing SQL, and starts your file over stdio once to list its tools. The live check expects `describe_table, run_sql`.
2. Try it by hand if you like: `uv run python exercises/stage5/mcp_server.py` starts the server and waits for JSON-RPC on standard input. Press `Ctrl+C` to stop it.
3. Open `exercises/stage5/mcp_client.py` and write `call_tool` and `list_tools`. Press `v`. The fixed check runs a tiny echo server from `tests/stage5/echo_server.py` over real stdio. The live check starts your `mcp_server.py` and expects `99` in the text of a `COUNT(*)` on `RAW_ORDERS`. If it reports a Snowflake error, finish `mcp_server` first and check that `[learn]` connects.
