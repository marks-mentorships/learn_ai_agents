"""Exercise: an agent whose tools come from an MCP server.

SYSTEM, DEFAULT_SERVER and open_session are ready-made below. You write
to_anthropic_tool(), run_tool() and run_agent().

TASK 1: write to_anthropic_tool(tool) -> dict. An MCP tool from session.list_tools()
has .name, .description and .input_schema (inputSchema on the wire). Return the
Anthropic tool shape:
    {"name": tool.name, "description": tool.description, "input_schema": tool.input_schema}

TASK 2: write async run_tool(session, name, tool_input, tool_use_id) -> dict. Await
session.call_tool(name, tool_input) and return
    {"type": "tool_result", "tool_use_id": tool_use_id, "content": text}
where text joins the .text of the result's text blocks with "\n". When result.is_error
is True, add "is_error": True. The server already turned a blocked query, a Snowflake
error or an unknown tool name into an error result, so there is nothing to catch here.

TASK 3: write run_agent(client, question, server_command=None, max_turns=8) -> dict.
Open ONE session for the whole run with
    async with open_session(server_command or DEFAULT_SERVER) as session:
inside an async def that you call with asyncio.run(). In the session:
1. tools = [to_anthropic_tool(t) for t in (await session.list_tools()).tools]
2. Run the Stage 3 loop: model os.environ.get("AGENT_MODEL", "claude-haiku-5-5"),
   max_tokens=1024, system=SYSTEM, tools=tools; append each reply.content unchanged;
   await run_tool for every tool_use block, all results in one user message.
3. Return {"answer": str, "turns": int, "stop": str}: the last reply's text, the
   number of calls, and the stop_reason, or "max_turns" after max_turns calls.

The live check asks how many rows are in RAW_ORDERS and expects 99 in the answer and
stop end_turn. It starts your mcp_server.py, which opens Snowflake, so finish
mcp_server first. If the answer has no 99 in it, Claude worded it differently; press v
again.

`client` is an anthropic.Anthropic client. The checker passes in a fake client and an
in-memory server first, then a real client and your real server.
Lesson: lessons/stage5/mcp_snowflake.html
"""

import asyncio
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from mcp import ClientSession, StdioServerParameters, stdio_client

SYSTEM = (
    "You are a Snowflake analyst. Answer questions about data in Snowflake by calling the tools. "
    "Always use fully qualified table names: LEARN_SNOWFLAKE.RAW.<TABLE>, such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS. "
    "Call describe_table when you do not know a table's columns, then query it with run_sql. "
    "Only read-only queries run: one SELECT, WITH, SHOW, DESCRIBE or EXPLAIN statement at a time. "
    "A tool result marked as an error says what went wrong. Read it and try another approach. "
    "Answer in one short sentence that includes the numbers you found."
)

DEFAULT_SERVER = [sys.executable, str(Path(__file__).resolve().with_name("mcp_server.py"))]


@asynccontextmanager
async def open_session(command: list[str]):
    params = StdioServerParameters(command=command[0], args=command[1:], env=dict(os.environ))
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


def to_anthropic_tool(tool) -> dict:
    # TODO: return {"name", "description", "input_schema"} from the MCP tool
    raise NotImplementedError("Write to_anthropic_tool(): turn one MCP tool into an Anthropic tool.")


async def run_tool(session, name: str, tool_input: dict, tool_use_id: str) -> dict:
    # TODO: await session.call_tool and return a tool_result block, with "is_error": True for an error result
    raise NotImplementedError("Write run_tool(): call the tool on the server and return a tool_result block.")


def run_agent(client, question: str, server_command: list[str] | None = None, max_turns: int = 8) -> dict:
    # TODO: one open_session for the whole run, the server's tools, and the Stage 3 loop
    raise NotImplementedError("Write run_agent(): the agent loop with tools from the MCP server.")
