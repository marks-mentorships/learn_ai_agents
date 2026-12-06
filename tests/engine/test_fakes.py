from tests.conftest import text_response, tool_response


def test_fake_responses_carry_usage():
    text = text_response("hi")
    assert text.usage.input_tokens == 100
    assert text.usage.output_tokens == 20
    tool = tool_response("run_sql", {}, input_tokens=7, output_tokens=3)
    assert tool.usage.input_tokens == 7
    assert tool.usage.output_tokens == 3


def test_mcp_session_lists_tools_of_a_tiny_server(mcp_session):
    import asyncio

    from mcp.server.mcpserver import MCPServer

    server = MCPServer("tiny")

    @server.tool()
    def add(a: int, b: int) -> int:
        """Add two numbers."""
        return a + b

    @server.tool()
    def shout(text: str) -> str:
        """Upper-case a string."""
        return text.upper()

    async def run():
        async with mcp_session(server) as session:
            listed = await session.list_tools()
            called = await session.call_tool("add", {"a": 2, "b": 3})
            return sorted(tool.name for tool in listed.tools), called.content[0].text

    names, added = asyncio.run(run())
    assert names == ["add", "shout"]
    assert added == "5"
