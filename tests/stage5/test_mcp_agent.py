"""Fixed test for exercises/stage5/mcp_agent.py. Uses a fake client and a small MCP
server connected in memory in place of open_session: no network, no Snowflake, no key."""

import asyncio
import importlib
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from conftest import text_response, tool_response

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage5.mcp_agent"))

QUESTION = "How many rows are in LEARN_SNOWFLAKE.RAW.RAW_ORDERS?"
TABLE = "LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
COUNT_SQL = f"SELECT COUNT(*) AS N FROM {TABLE}"
COMMAND = ["python", "my_server.py"]


def _server(calls: list):
    """A stand-in for mcp_server.py: the same two tools, canned answers, and a record of every call."""
    server = MCPServer("fake-snowflake")

    @server.tool()
    def run_sql(sql: str) -> dict:
        """Run one read-only query on Snowflake."""
        calls.append(("run_sql", sql))
        if sql.upper().startswith("DELETE"):
            raise ToolError("Query blocked: first word DELETE is not allowed")
        if sql == COUNT_SQL:
            return {"columns": ["N"], "rows": [[99]]}
        raise ToolError("ProgrammingError: Object does not exist or not authorized.")

    @server.tool()
    def describe_table(table: str) -> dict:
        """Get the column names and types of one table."""
        calls.append(("describe_table", table))
        return {"columns": [{"name": "ID", "type": "NUMBER(38,0)"}]}

    return server


@pytest.fixture
def server_calls(mcp_session, monkeypatch):
    """Replaces open_session with an in-memory connection to the fake server.
    Returns (tool calls the server saw, commands open_session was called with)."""
    calls, opened = [], []
    server = _server(calls)

    def open_session(command):
        opened.append(command)
        return mcp_session(server)

    monkeypatch.setattr(module, "open_session", open_session)
    return calls, opened


def _run(client, **kwargs):
    kwargs.setdefault("server_command", COMMAND)
    try:
        result = module.run_agent(client, QUESTION, **kwargs)
    except NotImplementedError:
        pytest.fail("run_agent() still raises NotImplementedError. Replace the raise with your code.")
    assert isinstance(result, dict), f"run_agent() returns a dict, got {type(result).__name__}."
    return result


def _expected_tools(mcp_session):
    async def run():
        async with mcp_session(_server([])) as session:
            return (await session.list_tools()).tools

    return {tool.name: tool for tool in asyncio.run(run())}


def test_to_anthropic_tool_converts_one_tool():
    tool = SimpleNamespace(
        name="run_sql",
        description="Run one query.",
        input_schema={"type": "object", "properties": {"sql": {"type": "string"}}, "required": ["sql"]},
    )
    try:
        converted = module.to_anthropic_tool(tool)
    except NotImplementedError:
        pytest.fail("to_anthropic_tool() still raises NotImplementedError. Replace the raise with your code.")
    print(f"OUTPUT: to_anthropic_tool(...) returned {converted!r}", flush=True)
    assert converted == {"name": "run_sql", "description": "Run one query.", "input_schema": tool.input_schema}, (
        'Return {"name": tool.name, "description": tool.description, "input_schema": tool.input_schema}.'
    )


def test_claude_gets_the_servers_tools(fake_client, server_calls, mcp_session):
    client = fake_client([text_response("Done.")])
    _run(client)
    sent = client.calls[0].get("tools") or []
    print(f"OUTPUT: tools sent to Claude: {[t.get('name') for t in sent]!r}", flush=True)
    expected = _expected_tools(mcp_session)
    assert sorted(t.get("name") for t in sent) == sorted(expected), "Send every tool from session.list_tools(), converted."
    for tool in sent:
        source = expected[tool["name"]]
        assert tool == {"name": source.name, "description": source.description, "input_schema": source.input_schema}, (
            f"{tool['name']} should be converted with to_anthropic_tool(): name, description and input_schema."
        )


def test_tool_use_goes_to_the_server(fake_client, server_calls):
    calls, opened = server_calls
    client = fake_client([
        tool_response("run_sql", {"sql": COUNT_SQL}, tool_id="toolu_count"),
        text_response(f"{TABLE} has 99 rows."),
    ])
    result = _run(client)
    sent = client.calls[1]["messages"][-1]
    print(f"OUTPUT: the server saw {calls!r}; sent back {sent!r}; result {result!r}", flush=True)
    assert calls == [("run_sql", COUNT_SQL)], "Send each tool_use block to session.call_tool(block.name, block.input)."
    assert sent.get("role") == "user" and len(sent.get("content", [])) == 1
    block = sent["content"][0]
    assert block.get("type") == "tool_result" and block.get("tool_use_id") == "toolu_count"
    assert "99" in str(block.get("content")), "The tool_result content is the text of the MCP result."
    assert not block.get("is_error"), "A result that is not an error has no is_error True."
    assert result == {"answer": f"{TABLE} has 99 rows.", "turns": 2, "stop": "end_turn"}


def test_an_mcp_error_becomes_an_error_tool_result(fake_client, server_calls):
    calls, _ = server_calls
    client = fake_client([
        tool_response("run_sql", {"sql": f"DELETE FROM {TABLE}"}, tool_id="toolu_del"),
        tool_response("not_a_tool", {}, tool_id="toolu_unknown"),
        tool_response("run_sql", {"sql": COUNT_SQL}, tool_id="toolu_count"),
        text_response("I cannot delete rows. There are 99."),
    ])
    result = _run(client)
    blocked = client.calls[1]["messages"][-1]["content"][0]
    unknown = client.calls[2]["messages"][-1]["content"][0]
    print(f"OUTPUT: blocked -> {blocked!r}; unknown tool -> {unknown!r}", flush=True)
    assert blocked.get("is_error") is True and "DELETE" in str(blocked.get("content")), (
        'When result.is_error is True, return the tool_result with "is_error": True and the error text.'
    )
    assert unknown.get("is_error") is True, "An unknown tool name comes back from the server as an error result too."
    assert result.get("stop") == "end_turn" and result.get("turns") == 4, "The loop goes on after an error result."


def test_one_session_for_the_whole_run(fake_client, server_calls):
    calls, opened = server_calls
    client = fake_client([
        tool_response("describe_table", {"table": TABLE}, tool_id="toolu_describe"),
        tool_response("run_sql", {"sql": COUNT_SQL}, tool_id="toolu_count"),
        text_response("99 rows."),
    ])
    _run(client)
    print(f"OUTPUT: open_session called with {opened!r}", flush=True)
    assert opened == [COMMAND], "Open one session with open_session(server_command) and use it for every turn."
    assert len(calls) == 2


def test_default_server_is_mcp_server_next_to_this_file(fake_client, server_calls):
    _, opened = server_calls
    _run(fake_client([text_response("Done.")]), server_command=None)
    print(f"OUTPUT: open_session called with {opened!r}", flush=True)
    assert len(opened) == 1
    command = opened[0]
    assert command == module.DEFAULT_SERVER, "Without server_command, use DEFAULT_SERVER."
    assert command[0] == sys.executable and Path(command[1]).name == "mcp_server.py"


def test_every_result_of_a_turn_in_one_message(fake_client, server_calls):
    both = SimpleNamespace(
        content=[
            SimpleNamespace(type="thinking", thinking="Columns, then count.", signature="sig-1"),
            SimpleNamespace(type="tool_use", id="toolu_describe", name="describe_table", input={"table": TABLE}),
            SimpleNamespace(type="tool_use", id="toolu_count", name="run_sql", input={"sql": COUNT_SQL}),
        ],
        stop_reason="tool_use",
    )
    client = fake_client([both, text_response("99 rows.")])
    _run(client)
    messages = client.calls[1].get("messages") or []
    print(f"OUTPUT: second call roles: {[m.get('role') for m in messages]!r}", flush=True)
    assert [m.get("role") for m in messages] == ["user", "assistant", "user"]
    assert messages[1]["content"] == both.content, "Append reply.content unchanged as the assistant message."
    assert [r.get("tool_use_id") for r in messages[2]["content"]] == ["toolu_describe", "toolu_count"]


def test_max_turns_stops_the_loop(fake_client, server_calls):
    client = fake_client([tool_response("run_sql", {"sql": COUNT_SQL}, tool_id=f"toolu_{n}") for n in range(2)])
    result = _run(client, max_turns=2)
    print(f"OUTPUT: result {result!r}", flush=True)
    assert result.get("stop") == "max_turns" and result.get("turns") == 2
    assert len(client.calls) == 2


def test_agent_settings(fake_client, server_calls, monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "model-from-env")
    client = fake_client([tool_response("run_sql", {"sql": COUNT_SQL}), text_response("99 rows.")])
    _run(client)
    for n, call in enumerate(client.calls, start=1):
        print(f"OUTPUT: call {n}: model={call.get('model')!r} max_tokens={call.get('max_tokens')!r}", flush=True)
        assert call.get("model") == "model-from-env", 'Read model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5") inside run_agent().'
        assert call.get("max_tokens") == 1024, "Pass max_tokens=1024."
        assert call.get("system") == module.SYSTEM, "Pass system=SYSTEM."
