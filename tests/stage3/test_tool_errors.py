"""Fixed test for exercises/stage3/tool_errors.py. Uses a fake client and a fake
connection: no network, no Snowflake, no key."""

import importlib
import json
import os
from types import SimpleNamespace

import pytest

from conftest import text_response, tool_response

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage3.tool_errors"))

QUESTION = "How many rows are in LEARN_SNOWFLAKE.RAW.RAW_ORDER? If that table does not exist, find the right one."
BAD_SQL = "SELECT COUNT(*) AS N FROM LEARN_SNOWFLAKE.RAW.RAW_ORDER"
GOOD_SQL = "SELECT COUNT(*) AS N FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
DESCRIBE_SQL = "DESCRIBE TABLE LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
MISSING = "002003 (42S02): SQL compilation error:\nObject 'LEARN_SNOWFLAKE.RAW.RAW_ORDER' does not exist or not authorized."


class ProgrammingError(Exception):
    """Stands in for snowflake.connector.errors.ProgrammingError."""


RESULTS = {
    BAD_SQL: ProgrammingError(MISSING),
    GOOD_SQL: (["N"], [(99,)]),
    DESCRIBE_SQL: (["name", "type"], [("ID", "NUMBER(38,0)"), ("STATUS", "VARCHAR(16777216)")]),
}


def _run_tool(conn, name, tool_input, tool_use_id="toolu_1"):
    try:
        result = module.run_tool(conn, name, tool_input, tool_use_id)
    except NotImplementedError:
        pytest.fail("run_tool() still raises NotImplementedError. Replace the raise with your code.")
    except Exception as e:
        pytest.fail(f"run_tool() let {type(e).__name__} escape. Catch it and return a tool_result with is_error True.")
    assert isinstance(result, dict), f"run_tool() returns a tool_result dict, got {type(result).__name__}."
    return result


def _run_agent(client, conn):
    try:
        return module.run_agent(client, conn, QUESTION)
    except NotImplementedError:
        pytest.fail("run_agent() still raises NotImplementedError. Write the loop, and use run_tool for every tool_use block.")


def test_run_tool_returns_the_result_as_json(fake_conn):
    result = _run_tool(fake_conn(RESULTS), "run_sql", {"sql": GOOD_SQL}, "toolu_ok")
    print(f"OUTPUT: run_tool(conn, 'run_sql', ...) returned {result!r}", flush=True)
    assert result.get("type") == "tool_result" and result.get("tool_use_id") == "toolu_ok", (
        'Return {"type": "tool_result", "tool_use_id": tool_use_id, "content": ...}.'
    )
    assert json.loads(result.get("content")) == {"columns": ["N"], "rows": [[99]]}, "On success, content is json.dumps(result)."
    assert not result.get("is_error"), "A tool that worked is not an error: leave is_error out, or set it to False."


def test_run_tool_runs_describe_table(fake_conn):
    conn = fake_conn(RESULTS)
    result = _run_tool(conn, "describe_table", {"table": "LEARN_SNOWFLAKE.RAW.RAW_ORDERS"})
    print(f"OUTPUT: describe_table result {result!r}", flush=True)
    assert conn.executed == [DESCRIBE_SQL], 'For describe_table, call describe_table(conn, tool_input["table"]).'
    assert json.loads(result["content"])["columns"][0] == {"name": "ID", "type": "NUMBER(38,0)"}


def test_tool_error_becomes_error_result(fake_conn):
    result = _run_tool(fake_conn(RESULTS), "run_sql", {"sql": BAD_SQL}, "toolu_bad")
    print(f"OUTPUT: run_tool() on a missing table returned {result!r}", flush=True)
    assert result.get("type") == "tool_result" and result.get("tool_use_id") == "toolu_bad", (
        "An error is still a tool_result block with the tool_use_id it answers."
    )
    assert result.get("is_error") is True, 'Set "is_error": True when the tool raised.'
    assert result.get("content") == f"ProgrammingError: {MISSING}", (
        'Set content to f"{type(e).__name__}: {e}", so Claude sees the error type and message.'
    )


def test_missing_input_becomes_error_result(fake_conn):
    conn = fake_conn(RESULTS)
    result = _run_tool(conn, "run_sql", {"query": GOOD_SQL})
    print(f"OUTPUT: run_sql without an sql key returned {result!r}", flush=True)
    assert result.get("is_error") is True and "sql" in (result.get("content") or ""), (
        "Any exception becomes an error result, including a KeyError from a missing input. Put the error message in content."
    )
    assert conn.executed == []


def test_unknown_tool_becomes_error_result(fake_conn):
    conn = fake_conn(RESULTS)
    result = _run_tool(conn, "drop_table", {"table": "LEARN_SNOWFLAKE.RAW.RAW_ORDERS"}, "toolu_x")
    print(f"OUTPUT: run_tool(conn, 'drop_table', ...) returned {result!r}", flush=True)
    assert result.get("is_error") is True and result.get("tool_use_id") == "toolu_x", "An unknown tool name is an error result too."
    content = result.get("content") or ""
    assert "drop_table" in content, "Name the unknown tool in the error, so Claude knows which call failed."
    for tool in module.TOOLS:
        assert tool["name"] in content, f"List the tools Claude can use in the error: {tool['name']} is missing."
    assert conn.executed == []


def test_agent_recovers_after_a_failing_tool(fake_client, fake_conn):
    client = fake_client([
        tool_response("run_sql", {"sql": BAD_SQL}, tool_id="toolu_bad"),
        tool_response("run_sql", {"sql": GOOD_SQL}, tool_id="toolu_good"),
        text_response("RAW_ORDER does not exist. LEARN_SNOWFLAKE.RAW.RAW_ORDERS has 99 rows."),
    ])
    conn = fake_conn(RESULTS)
    result = _run_agent(client, conn)
    print(f"OUTPUT: {len(client.calls)} calls, SQL {conn.executed!r}, result {result!r}", flush=True)
    assert len(client.calls) == 3, "The loop goes on after a failing tool: the error goes back to Claude, which tries again."
    assert result.get("stop") == "end_turn" and result.get("turns") == 3
    assert "99" in (result.get("answer") or "")
    sent = client.calls[1]["messages"][-1]
    assert sent.get("role") == "user", "The error result goes back in a user message."
    error = sent["content"][0]
    assert error.get("tool_use_id") == "toolu_bad" and error.get("is_error") is True, (
        "Send the failing tool's result back with is_error True: use run_tool for every tool_use block."
    )
    assert "does not exist" in error.get("content", "")
    good = client.calls[2]["messages"][-1]["content"][0]
    assert good.get("tool_use_id") == "toolu_good" and not good.get("is_error")


def test_agent_sends_an_unknown_tool_back_as_an_error(fake_client, fake_conn):
    client = fake_client([
        tool_response("list_tables", {"schema": "LEARN_SNOWFLAKE.RAW"}, tool_id="toolu_list"),
        text_response("I can only use run_sql and describe_table."),
    ])
    result = _run_agent(client, fake_conn(RESULTS))
    error = client.calls[1]["messages"][-1]["content"][0]
    print(f"OUTPUT: result for an unknown tool: {error!r}", flush=True)
    assert error.get("tool_use_id") == "toolu_list" and error.get("is_error") is True
    assert result.get("stop") == "end_turn"


def test_agent_sends_every_result_of_a_turn_in_one_message(fake_client, fake_conn):
    both = SimpleNamespace(
        content=[
            SimpleNamespace(type="tool_use", id="toolu_describe", name="describe_table", input={"table": "LEARN_SNOWFLAKE.RAW.RAW_ORDERS"}),
            SimpleNamespace(type="tool_use", id="toolu_count", name="run_sql", input={"sql": GOOD_SQL}),
        ],
        stop_reason="tool_use",
    )
    client = fake_client([both, text_response("LEARN_SNOWFLAKE.RAW.RAW_ORDERS has 99 rows.")])
    conn = fake_conn(RESULTS)
    result = _run_agent(client, conn)
    messages = client.calls[1].get("messages") or []
    print(f"OUTPUT: second call roles: {[m.get('role') for m in messages]!r}", flush=True)
    assert [m.get("role") for m in messages] == ["user", "assistant", "user"], (
        "Two tool_use blocks in one reply get one user message with two tool_result blocks, not two messages."
    )
    ids = [r.get("tool_use_id") for r in messages[2]["content"] if isinstance(r, dict)]
    assert ids == ["toolu_describe", "toolu_count"], "Put the results in the order of the tool_use blocks."
    assert conn.executed == [DESCRIBE_SQL, GOOD_SQL] and result.get("turns") == 2


def test_agent_settings(fake_client, fake_conn, monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "model-from-env")
    client = fake_client([tool_response("run_sql", {"sql": GOOD_SQL}), text_response("99 rows.")])
    _run_agent(client, fake_conn(RESULTS))
    for n, call in enumerate(client.calls, start=1):
        print(f"OUTPUT: call {n}: model={call.get('model')!r} max_tokens={call.get('max_tokens')!r}", flush=True)
        assert call.get("model") == "model-from-env", 'Read model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5") inside run_agent().'
        assert call.get("max_tokens") == 1024, "Pass max_tokens=1024."
        assert call.get("tools") == module.TOOLS and call.get("system") == module.SYSTEM, "Pass tools=TOOLS and system=SYSTEM."
