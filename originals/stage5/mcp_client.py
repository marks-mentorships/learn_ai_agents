"""Exercise: an MCP client over stdio.

count_orders_via_server is ready-made below. You write call_tool() and list_tools().

TASK 1: write call_tool(command, name, arguments) -> dict. command is the server to
start, such as [sys.executable, "exercises/stage5/mcp_server.py"].
1. Build StdioServerParameters(command=command[0], args=command[1:], env=dict(os.environ)).
   The env copy matters: without it the server process starts with only a few default
   variables, and your mcp_server.py would not see SNOWFLAKE_CONNECTION.
2. Start the server and open a session, then call the tool:
       async with stdio_client(params) as (read, write):
           async with ClientSession(read, write) as session:
               await session.initialize()
               result = await session.call_tool(name, arguments)
3. Return {"is_error": result.is_error, "text": ...}, where text joins the .text of
   every block in result.content whose .type is "text", with "\n" between them.
   is_error is a plain bool. A tool that fails still returns a result: is_error is True
   and the text says what went wrong.

TASK 2: write list_tools(command) -> list[str]: the same start-up, then
session.list_tools(), and return tool.name for every tool in .tools.

Both are plain functions: put the async code in an async def and call it with
asyncio.run(), so callers need no await.

The live check calls count_orders_via_server(). It starts your mcp_server.py as a real
server process, which opens Snowflake itself, and expects 99 in the text. Finish
mcp_server first. It needs no API key.

Lesson: lessons/stage5/mcp_basics.html
"""

import asyncio
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters, stdio_client


def call_tool(command: list[str], name: str, arguments: dict) -> dict:
    # TODO: start the server over stdio, call the tool, return {"is_error": bool, "text": str}
    raise NotImplementedError("Write call_tool(): start the server, call one tool, return is_error and the text.")


def list_tools(command: list[str]) -> list[str]:
    # TODO: start the server over stdio and return the names of its tools
    raise NotImplementedError("Write list_tools(): start the server and return its tool names.")


def count_orders_via_server() -> dict:
    server = Path(__file__).resolve().with_name("mcp_server.py")
    return call_tool([sys.executable, str(server)], "run_sql", {"sql": "SELECT COUNT(*) AS N FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"})
