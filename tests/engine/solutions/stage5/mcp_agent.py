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
    return {"name": tool.name, "description": tool.description or "", "input_schema": tool.input_schema}


async def run_tool(session, name: str, tool_input: dict, tool_use_id: str) -> dict:
    result = await session.call_tool(name, tool_input)
    text = "\n".join(block.text for block in result.content if block.type == "text")
    block = {"type": "tool_result", "tool_use_id": tool_use_id, "content": text}
    if result.is_error:
        block["is_error"] = True
    return block


def _text(reply) -> str:
    return "".join(block.text for block in reply.content if block.type == "text").strip()


async def _loop(client, session, question: str, max_turns: int) -> dict:
    listed = await session.list_tools()
    tools = [to_anthropic_tool(tool) for tool in listed.tools]
    model = os.environ.get("AGENT_MODEL", "claude-haiku-5-5")
    messages = [{"role": "user", "content": question}]
    reply = None
    for turn in range(1, max_turns + 1):
        reply = client.messages.create(model=model, max_tokens=1024, system=SYSTEM, tools=tools, messages=messages)
        messages.append({"role": "assistant", "content": reply.content})
        if reply.stop_reason != "tool_use":
            return {"answer": _text(reply), "turns": turn, "stop": reply.stop_reason}
        results = [await run_tool(session, b.name, b.input, b.id) for b in reply.content if b.type == "tool_use"]
        messages.append({"role": "user", "content": results})
    return {"answer": _text(reply) if reply else "", "turns": max_turns, "stop": "max_turns"}


def run_agent(client, question: str, server_command: list[str] | None = None, max_turns: int = 8) -> dict:
    async def main():
        async with open_session(server_command or DEFAULT_SERVER) as session:
            return await _loop(client, session, question, max_turns)

    return asyncio.run(main())
