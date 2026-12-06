"""A tiny MCP server for the mcp_client fixed test. Run it with `python echo_server.py`;
it talks MCP over stdin and stdout and never touches the network."""

import os

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

mcp = MCPServer("echo")


@mcp.tool()
def echo(text: str) -> str:
    """Return the text unchanged."""
    return text


@mcp.tool()
def fail(message: str) -> str:
    """Always fail with the given message."""
    raise ToolError(message)


@mcp.tool()
def read_env(name: str) -> str:
    """Return the value of one environment variable of the server process, or an empty string."""
    return os.environ.get(name, "")


if __name__ == "__main__":
    mcp.run()
