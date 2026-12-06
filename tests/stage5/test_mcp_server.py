"""Fixed test for exercises/stage5/mcp_server.py. Connects an MCP client to your server
in memory, with get_conn replaced by a fake connection: no network, no Snowflake, no key."""

import asyncio
import importlib
import json
import os
import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters, stdio_client

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage5.mcp_server"))

COUNT_SQL = "SELECT COUNT(*) AS N FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
DESCRIBE_SQL = "DESCRIBE TABLE LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
MANY_SQL = "SELECT ID FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
MISSING_SQL = "SELECT COUNT(*) AS N FROM LEARN_SNOWFLAKE.RAW.RAW_ORDER"
SETTINGS = [
    "USE ROLE LEARN_READER",
    "USE SECONDARY ROLES NONE",
    "USE WAREHOUSE LEARN_WH",
    "ALTER SESSION SET STATEMENT_TIMEOUT_IN_SECONDS = 30",
    "ALTER SESSION SET QUERY_TAG = 'learn-mcp'",
]
DONE = (["status"], [("Statement executed successfully.",)])
CRASHED = "Error executing tool"


class ProgrammingError(Exception):
    """Stands in for snowflake.connector.errors.ProgrammingError."""


RESULTS = {
    COUNT_SQL: (["N"], [(99,)]),
    DESCRIBE_SQL: (["name", "type", "kind"], [("ID", "NUMBER(38,0)", "COLUMN"), ("STATUS", "VARCHAR(16777216)", "COLUMN")]),
    MANY_SQL: (["ID"], [(n,) for n in range(1, 100)]),
    MISSING_SQL: ProgrammingError("002003 (42S02): Object 'LEARN_SNOWFLAKE.RAW.RAW_ORDER' does not exist or not authorized."),
}


@pytest.fixture
def conn(fake_conn, monkeypatch):
    """A fake Snowflake connection that get_conn hands to the tools."""
    connection = fake_conn(RESULTS)
    monkeypatch.setattr(module, "get_conn", lambda: connection)
    return connection


def _session_run(mcp_session, steps):
    """Run `steps(session)` against your server in memory and return what it returns."""

    async def run():
        async with mcp_session(module.mcp) as session:
            return await steps(session)

    return asyncio.run(run())


def _call(mcp_session, name, arguments):
    async def steps(session):
        return await session.call_tool(name, arguments)

    result = _session_run(mcp_session, steps)
    text = "\n".join(block.text for block in result.content if block.type == "text")
    if result.is_error and text.startswith("Unknown tool"):
        pytest.fail(f"The server has no tool {name!r}. Put @mcp.tool() on the line above def {name}.")
    return result.is_error, text


def _ok(mcp_session, name, arguments):
    is_error, text = _call(mcp_session, name, arguments)
    print(f"OUTPUT: {name}({arguments!r}) gave is_error={is_error!r}, text={text!r}", flush=True)
    if is_error and text.strip() == f"{CRASHED} {name}":
        pytest.fail(
            f"{name} raised something other than ToolError, so the client saw only {text!r}. "
            "Is it still raising NotImplementedError?"
        )
    assert not is_error, f"{name} returned an error result: {text}"
    return json.loads(text)


def test_server_lists_two_tools(mcp_session):
    async def steps(session):
        return await session.list_tools()

    listed = _session_run(mcp_session, steps)
    tools = {tool.name: tool for tool in listed.tools}
    print(f"OUTPUT: the server lists {sorted(tools)!r}", flush=True)
    assert module.mcp.name == "learn-snowflake", 'Create the server with MCPServer("learn-snowflake").'
    assert sorted(tools) == ["describe_table", "run_sql"], "Register run_sql and describe_table with @mcp.tool()."
    assert tools["run_sql"].input_schema.get("required") == ["sql"], "run_sql takes one argument, sql: str."
    assert tools["describe_table"].input_schema.get("required") == ["table"], "describe_table takes one argument, table: str."
    for tool in tools.values():
        assert (tool.description or "").strip(), f"Give {tool.name} a docstring: it becomes the description Claude reads."


def test_list_tool_names_reads_your_server():
    names = module.list_tool_names()
    print(f"OUTPUT: list_tool_names() returned {names!r}", flush=True)
    assert names == "describe_table, run_sql", "Register run_sql and describe_table with @mcp.tool()."


def test_run_sql_returns_columns_and_rows(mcp_session, conn):
    result = _ok(mcp_session, "run_sql", {"sql": COUNT_SQL})
    assert result == {"columns": ["N"], "rows": [[99]]}, 'Return the Stage 2 shape: {"columns": [...], "rows": [[...]]}.'
    assert conn.executed == [COUNT_SQL]


def test_run_sql_returns_at_most_50_rows(mcp_session, conn):
    result = _ok(mcp_session, "run_sql", {"sql": MANY_SQL})
    print(f"OUTPUT: {len(result.get('rows', []))} rows came back", flush=True)
    assert len(result.get("rows", [])) == 50, "Return at most 50 rows: query(conn, sql) already does it."


def test_blocked_sql_never_reaches_snowflake(mcp_session, conn):
    is_error, text = _call(mcp_session, "run_sql", {"sql": "DELETE FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"})
    print(f"OUTPUT: is_error={is_error!r}, text={text!r}, SQL run {conn.executed!r}", flush=True)
    assert conn.executed == [], "Check the SQL with check_sql before it reaches the connection."
    assert is_error is True, "A blocked query is an error result: raise ToolError."
    assert "DELETE" in text and text.strip() != f"{CRASHED} run_sql", (
        "Put the guard's reason in the ToolError, so Claude can read why. A plain ValueError reaches "
        "the client only as 'Error executing tool run_sql'."
    )


def test_server_tool_error_is_an_error_result(mcp_session, conn):
    async def steps(session):
        bad = await session.call_tool("run_sql", {"sql": MISSING_SQL})
        blocked = await session.call_tool("run_sql", {"sql": "SELECT 1; DROP TABLE LEARN_SNOWFLAKE.RAW.RAW_ORDERS"})
        after = await session.call_tool("run_sql", {"sql": COUNT_SQL})
        return bad, blocked, after

    bad, blocked, after = _session_run(mcp_session, steps)
    bad_text = "\n".join(b.text for b in bad.content if b.type == "text")
    print(f"OUTPUT: bad SQL gave is_error={bad.is_error!r}, text={bad_text!r}", flush=True)
    if bad_text.startswith("Unknown tool"):
        pytest.fail("The server has no tool 'run_sql'. Put @mcp.tool() on the line above def run_sql.")
    assert bad.is_error is True, "Snowflake's error is an error result, not a dropped session."
    assert "does not exist" in bad_text, (
        "Catch the Snowflake error and raise ToolError with its text, such as f\"{type(e).__name__}: {e}\"."
    )
    assert blocked.is_error is True
    assert after.is_error is False and "99" in after.content[0].text, "The same session keeps working after an error."


def test_describe_table_returns_names_and_types(mcp_session, conn):
    result = _ok(mcp_session, "describe_table", {"table": "LEARN_SNOWFLAKE.RAW.RAW_ORDERS"})
    assert result == {"columns": [{"name": "ID", "type": "NUMBER(38,0)"}, {"name": "STATUS", "type": "VARCHAR(16777216)"}]}
    assert conn.executed == [DESCRIBE_SQL]


def test_describe_table_guards_the_table_name(mcp_session, conn):
    is_error, text = _call(mcp_session, "describe_table", {"table": "LEARN_SNOWFLAKE.RAW.RAW_ORDERS; DROP TABLE LEARN_SNOWFLAKE.RAW.RAW_ORDERS"})
    print(f"OUTPUT: is_error={is_error!r}, text={text!r}, SQL run {conn.executed!r}", flush=True)
    assert conn.executed == [], (
        "The table name goes into SQL, so check f\"DESCRIBE TABLE {table}\" with check_sql before running it."
    )
    assert is_error is True


def _prepare_answers(sql):
    if sql in SETTINGS:
        return DONE
    if sql == "SELECT CURRENT_ROLE(), CURRENT_WAREHOUSE()":
        return (["CURRENT_ROLE()", "CURRENT_WAREHOUSE()"], [("LEARN_READER", "LEARN_WH")])
    if sql == "SHOW PARAMETERS LIKE 'STATEMENT_TIMEOUT_IN_SECONDS' IN SESSION":
        return (["key", "value", "default", "level", "description"], [("STATEMENT_TIMEOUT_IN_SECONDS", "30", "172800", "SESSION", "")])
    raise AssertionError(f"get_conn() ran {sql!r}; it only opens the connection and calls prepare(conn).")


def test_get_conn_opens_one_prepared_connection(fake_conn, monkeypatch):
    import snowflake.connector

    opened = []

    def connect(**kwargs):
        opened.append(kwargs)
        return fake_conn(_prepare_answers)

    monkeypatch.setattr(snowflake.connector, "connect", connect)
    monkeypatch.setattr(module, "_conn", None)
    monkeypatch.setenv("SNOWFLAKE_CONNECTION", "mine")
    try:
        first = module.get_conn()
        second = module.get_conn()
    except NotImplementedError:
        pytest.fail("get_conn() still raises NotImplementedError. Replace the raise with your code.")
    print(f"OUTPUT: connect() called with {opened!r}, SQL run {getattr(first, 'executed', None)!r}", flush=True)
    assert opened == [{"connection_name": "mine"}], (
        'Open one connection with snowflake.connector.connect(connection_name=os.environ.get("SNOWFLAKE_CONNECTION", "learn")).'
    )
    assert first is second, "Keep the connection in _conn and hand back the same one on every call."
    assert first.executed[:5] == SETTINGS, "Call prepare(conn) on the new connection before you return it."


def test_get_conn_defaults_to_learn(fake_conn, monkeypatch):
    import snowflake.connector

    opened = []
    monkeypatch.setattr(snowflake.connector, "connect", lambda **kw: opened.append(kw) or fake_conn(_prepare_answers))
    monkeypatch.setattr(module, "_conn", None)
    monkeypatch.delenv("SNOWFLAKE_CONNECTION", raising=False)
    try:
        module.get_conn()
    except NotImplementedError:
        pytest.fail("get_conn() still raises NotImplementedError. Replace the raise with your code.")
    assert opened == [{"connection_name": "learn"}]


def test_server_runs_over_stdio_without_connecting():
    """Starts your file as a real MCP server process, as Claude Code or Cursor would."""
    path = Path(module.__file__).resolve()
    env = dict(os.environ, SNOWFLAKE_CONNECTION="no-such-connection")

    async def run():
        params = StdioServerParameters(command=sys.executable, args=[str(path)], env=env)
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                return await session.list_tools()

    try:
        listed = asyncio.run(asyncio.wait_for(run(), timeout=30))
    except Exception as e:
        pytest.fail(
            f"python {path.name} did not answer as an MCP server ({type(e).__name__}: {e}). "
            'End the file with: if __name__ == "__main__": mcp.run(), and open Snowflake only inside get_conn().'
        )
    names = sorted(tool.name for tool in listed.tools)
    print(f"OUTPUT: over stdio the server lists {names!r}", flush=True)
    assert names == ["describe_table", "run_sql"], "Register run_sql and describe_table with @mcp.tool()."
