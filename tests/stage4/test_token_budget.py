"""Fixed test for exercises/stage4/token_budget.py. Uses a fake client and a fake
connection: no network, no Snowflake, no key."""

import importlib
import json
import os
from types import SimpleNamespace

import pytest

from conftest import text_response, tool_response

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage4.token_budget"))

QUESTION = "How many rows are in LEARN_SNOWFLAKE.RAW.RAW_ORDERS?"
COUNT_SQL = "SELECT COUNT(*) AS N FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
DESCRIBE_SQL = "DESCRIBE TABLE LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
MISSING_SQL = "SELECT COUNT(*) AS N FROM LEARN_SNOWFLAKE.RAW.RAW_ORDER"


class ProgrammingError(Exception):
    """Stands in for snowflake.connector.errors.ProgrammingError."""


RESULTS = {
    COUNT_SQL: (["N"], [(99,)]),
    DESCRIBE_SQL: (["name", "type"], [("ID", "NUMBER(38,0)"), ("STATUS", "VARCHAR(16777216)")]),
    MISSING_SQL: ProgrammingError("Object 'LEARN_SNOWFLAKE.RAW.RAW_ORDER' does not exist or not authorized."),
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


def _run_agent(client, conn, **kwargs):
    try:
        return module.run_agent(client, conn, QUESTION, **kwargs)
    except NotImplementedError:
        pytest.fail("run_agent() still raises NotImplementedError. Write the loop with a token budget.")


def test_run_tool_runs_an_allowed_query(fake_conn):
    conn = fake_conn(RESULTS)
    result = _run_tool(conn, "run_sql", {"sql": COUNT_SQL}, "toolu_ok")
    print(f"OUTPUT: run_tool(conn, 'run_sql', ...) returned {result!r}", flush=True)
    assert result.get("type") == "tool_result" and result.get("tool_use_id") == "toolu_ok"
    assert json.loads(result.get("content")) == {"columns": ["N"], "rows": [[99]]}, "On success, content is json.dumps(result)."
    assert not result.get("is_error")
    assert conn.executed == [COUNT_SQL]


def test_run_tool_blocks_sql_that_check_sql_rejects(fake_conn):
    conn = fake_conn(RESULTS)
    sql = "DROP TABLE LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
    result = _run_tool(conn, "run_sql", {"sql": sql}, "toolu_drop")
    print(f"OUTPUT: run_tool() on {sql!r} returned {result!r}", flush=True)
    assert conn.executed == [], "Call check_sql before run_sql, and do not run a query it rejects."
    assert result.get("tool_use_id") == "toolu_drop" and result.get("is_error") is True, (
        "A blocked query is an error tool_result, so Claude reads why and can try a SELECT instead."
    )
    _, reason = module.check_sql(sql)
    assert reason in (result.get("content") or ""), "Put the reason from check_sql in the content."


def test_run_tool_describe_table_and_errors(fake_conn):
    conn = fake_conn(RESULTS)
    described = _run_tool(conn, "describe_table", {"table": "LEARN_SNOWFLAKE.RAW.RAW_ORDERS"})
    failed = _run_tool(conn, "run_sql", {"sql": MISSING_SQL}, "toolu_bad")
    unknown = _run_tool(conn, "drop_table", {}, "toolu_x")
    print(f"OUTPUT: describe {described!r}, failing query {failed!r}, unknown tool {unknown!r}", flush=True)
    assert json.loads(described["content"])["columns"][0] == {"name": "ID", "type": "NUMBER(38,0)"}
    assert failed.get("is_error") is True and failed.get("content", "").startswith("ProgrammingError: "), (
        'A tool that raises is still a result: content f"{type(e).__name__}: {e}", is_error True.'
    )
    assert unknown.get("is_error") is True and "drop_table" in unknown.get("content", "")


def test_tokens_add_up_over_every_call(fake_client, fake_conn):
    client = fake_client([
        tool_response("describe_table", {"table": "LEARN_SNOWFLAKE.RAW.RAW_ORDERS"}, input_tokens=100, output_tokens=20),
        tool_response("run_sql", {"sql": COUNT_SQL}, input_tokens=150, output_tokens=30),
        text_response("LEARN_SNOWFLAKE.RAW.RAW_ORDERS has 99 rows.", input_tokens=200, output_tokens=10),
    ])
    result = _run_agent(client, fake_conn(RESULTS))
    print(f"OUTPUT: result {result!r}", flush=True)
    assert set(result) >= {"answer", "turns", "stop", "tokens"}, 'Return {"answer", "turns", "stop", "tokens"}.'
    assert result["tokens"] == 510, "tokens is input_tokens + output_tokens from reply.usage, added up over every call."
    assert result["stop"] == "end_turn" and result["turns"] == 3
    assert "99" in result["answer"]


def test_budget_stops_before_the_tools_run(fake_client, fake_conn):
    client = fake_client([
        tool_response("run_sql", {"sql": COUNT_SQL}, input_tokens=15000, output_tokens=6000),
        text_response("never sent"),
    ])
    conn = fake_conn(RESULTS)
    result = _run_agent(client, conn, max_total_tokens=20000)
    print(f"OUTPUT: {len(client.calls)} calls, SQL {conn.executed!r}, result {result!r}", flush=True)
    assert result.get("stop") == "budget", 'When the total is over max_total_tokens after a call, stop with "budget".'
    assert conn.executed == [], "Check the budget before you run that call's tools: the query must not run."
    assert len(client.calls) == 1 and result.get("turns") == 1 and result.get("tokens") == 21000


def test_budget_counts_earlier_calls(fake_client, fake_conn):
    client = fake_client([
        tool_response("run_sql", {"sql": COUNT_SQL}, tool_id="toolu_1", input_tokens=5000, output_tokens=100),
        tool_response("describe_table", {"table": "LEARN_SNOWFLAKE.RAW.RAW_ORDERS"}, tool_id="toolu_2", input_tokens=5200, output_tokens=100),
        text_response("never sent"),
    ])
    conn = fake_conn(RESULTS)
    result = _run_agent(client, conn, max_total_tokens=10000)
    print(f"OUTPUT: {len(client.calls)} calls, SQL {conn.executed!r}, result {result!r}", flush=True)
    assert result.get("stop") == "budget" and result.get("turns") == 2 and result.get("tokens") == 10400, (
        "The budget is for the whole run: 5,100 then 5,300 tokens makes 10,400, over 10,000."
    )
    assert conn.executed == [COUNT_SQL], "The first call's tool ran; the second call's tool must not."


def test_reaching_the_budget_exactly_is_not_over(fake_client, fake_conn):
    client = fake_client([
        tool_response("run_sql", {"sql": COUNT_SQL}, input_tokens=100, output_tokens=20),
        text_response("99 rows.", input_tokens=100, output_tokens=20),
    ])
    result = _run_agent(client, fake_conn(RESULTS), max_total_tokens=240)
    print(f"OUTPUT: result {result!r}", flush=True)
    assert result.get("stop") == "end_turn" and result.get("tokens") == 240, "Stop only when the total is over the budget (>), not equal."



def test_a_finished_answer_over_budget_still_ends_on_its_stop_reason(fake_client, fake_conn):
    client = fake_client([
        tool_response("run_sql", {"sql": COUNT_SQL}, input_tokens=100, output_tokens=20),
        text_response("LEARN_SNOWFLAKE.RAW.RAW_ORDERS has 99 rows.", input_tokens=500, output_tokens=50),
    ])
    result = _run_agent(client, fake_conn(RESULTS), max_total_tokens=300)
    print(f"OUTPUT: result {result!r}", flush=True)
    assert result.get("stop") == "end_turn" and result.get("tokens") == 670, (
        "Check stop_reason before the budget: once Claude has answered, there is nothing left to save."
    )
    assert "99" in (result.get("answer") or ""), "Return the answer Claude gave."

def test_blocked_query_goes_back_to_claude(fake_client, fake_conn):
    client = fake_client([
        tool_response("run_sql", {"sql": "DELETE FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"}, tool_id="toolu_del"),
        tool_response("run_sql", {"sql": COUNT_SQL}, tool_id="toolu_count"),
        text_response("I cannot delete rows. LEARN_SNOWFLAKE.RAW.RAW_ORDERS has 99 rows."),
    ])
    conn = fake_conn(RESULTS)
    result = _run_agent(client, conn)
    sent = client.calls[1]["messages"][-1]
    print(f"OUTPUT: SQL run {conn.executed!r}, result sent back {sent!r}", flush=True)
    assert conn.executed == [COUNT_SQL], "The DELETE never reaches Snowflake."
    assert sent.get("role") == "user" and sent["content"][0].get("is_error") is True, "Use run_tool for every tool_use block."
    assert result.get("stop") == "end_turn" and result.get("turns") == 3


def test_max_turns_still_applies(fake_client, fake_conn):
    client = fake_client([tool_response("run_sql", {"sql": COUNT_SQL}, tool_id=f"toolu_{n}") for n in range(2)])
    result = _run_agent(client, fake_conn(RESULTS), max_turns=2)
    print(f"OUTPUT: result {result!r}", flush=True)
    assert result.get("stop") == "max_turns" and result.get("turns") == 2 and result.get("tokens") == 240


def test_every_result_of_a_turn_in_one_message(fake_client, fake_conn):
    both = SimpleNamespace(
        content=[
            SimpleNamespace(type="tool_use", id="toolu_describe", name="describe_table", input={"table": "LEARN_SNOWFLAKE.RAW.RAW_ORDERS"}),
            SimpleNamespace(type="tool_use", id="toolu_count", name="run_sql", input={"sql": COUNT_SQL}),
        ],
        stop_reason="tool_use",
        usage=SimpleNamespace(input_tokens=100, output_tokens=20),
    )
    client = fake_client([both, text_response("99 rows.")])
    conn = fake_conn(RESULTS)
    _run_agent(client, conn)
    messages = client.calls[1].get("messages") or []
    print(f"OUTPUT: second call roles: {[m.get('role') for m in messages]!r}", flush=True)
    assert [m.get("role") for m in messages] == ["user", "assistant", "user"]
    assert [r.get("tool_use_id") for r in messages[2]["content"]] == ["toolu_describe", "toolu_count"]
    assert messages[1]["content"] == both.content, "Append reply.content unchanged as the assistant message."


def test_agent_settings(fake_client, fake_conn, monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "model-from-env")
    client = fake_client([tool_response("run_sql", {"sql": COUNT_SQL}), text_response("99 rows.")])
    _run_agent(client, fake_conn(RESULTS))
    for n, call in enumerate(client.calls, start=1):
        print(f"OUTPUT: call {n}: model={call.get('model')!r} max_tokens={call.get('max_tokens')!r}", flush=True)
        assert call.get("model") == "model-from-env", 'Read model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5") inside run_agent().'
        assert call.get("max_tokens") == 1024, "Pass max_tokens=1024."
        assert call.get("tools") == module.TOOLS and call.get("system") == module.SYSTEM, "Pass tools=TOOLS and system=SYSTEM."
