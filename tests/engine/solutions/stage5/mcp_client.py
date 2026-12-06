import asyncio
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters, stdio_client


def _params(command: list[str]) -> StdioServerParameters:
    return StdioServerParameters(command=command[0], args=command[1:], env=dict(os.environ))


async def _call_tool(command: list[str], name: str, arguments: dict) -> dict:
    async with stdio_client(_params(command)) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(name, arguments)
    text = "\n".join(block.text for block in result.content if block.type == "text")
    return {"is_error": bool(result.is_error), "text": text}


async def _list_tools(command: list[str]) -> list[str]:
    async with stdio_client(_params(command)) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
    return [tool.name for tool in listed.tools]


def call_tool(command: list[str], name: str, arguments: dict) -> dict:
    return asyncio.run(_call_tool(command, name, arguments))


def list_tools(command: list[str]) -> list[str]:
    return asyncio.run(_list_tools(command))


def count_orders_via_server() -> dict:
    server = Path(__file__).resolve().with_name("mcp_server.py")
    return call_tool([sys.executable, str(server)], "run_sql", {"sql": "SELECT COUNT(*) AS N FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"})
