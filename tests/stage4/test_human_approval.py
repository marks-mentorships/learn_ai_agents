"""Fixed test for exercises/stage4/human_approval.py. Uses a fake client and a fake
connection: no network, no Snowflake, no key."""

import importlib
import os
from types import SimpleNamespace

import pytest

from conftest import text_response, tool_response

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage4.human_approval"))

QUESTION = "How many rows are in LEARN_SNOWFLAKE.RAW.RAW_ORDERS?"
COUNT_SQL = "SELECT COUNT(*) AS N FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
DESCRIBE_SQL = "DESCRIBE TABLE LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
DENIED = "The user did not approve this query."


class Log:
    """Records approvals and queries in the order they happen."""

    def __init__(self, answers):
        self.answers = list(answers)
        self.events = []

    def approve(self, sql):
        self.events.append(("approve", sql))
        return self.answers.pop(0)

    def conn(self, fake_conn):
        results = {
            COUNT_SQL: (["N"], [(99,)]),
            DESCRIBE_SQL: (["name", "type"], [("ID", "NUMBER(38,0)")]),
        }

        def answer(sql):
            self.events.append(("run", sql))
            return results[sql]

        return fake_conn(answer)


def _run_agent(client, conn, approve, **kwargs):
    try:
        return module.run_agent(client, conn, QUESTION, approve, **kwargs)
    except NotImplementedError:
        pytest.fail("run_agent() still raises NotImplementedError. Write the loop with an approve() check before run_sql.")


def test_approve_is_asked_before_the_query_runs(fake_client, fake_conn):
    log = Log([True])
    client = fake_client([tool_response("run_sql", {"sql": COUNT_SQL}), text_response("99 rows.")])
    result = _run_agent(client, log.conn(fake_conn), log.approve)
    print(f"OUTPUT: events {log.events!r}, result {result!r}", flush=True)
    assert log.events == [("approve", COUNT_SQL), ("run", COUNT_SQL)], (
        "Call approve(sql) with the exact SQL Claude wrote, before run_sql runs it."
    )
    assert result.get("stop") == "end_turn" and "99" in (result.get("answer") or "")


def test_denied_query_does_not_run_and_claude_is_told(fake_client, fake_conn):
    log = Log([False])
    client = fake_client([
        tool_response("run_sql", {"sql": COUNT_SQL}, tool_id="toolu_denied"),
        text_response("The query was not approved, so I cannot count the rows."),
    ])
    conn = log.conn(fake_conn)
    result = _run_agent(client, conn, log.approve)
    print(f"OUTPUT: events {log.events!r}, result {result!r}", flush=True)
    assert conn.executed == [], "A query the user did not approve never reaches Snowflake."
    assert len(client.calls) == 2, "The loop goes on after a denial: Claude gets the result and answers."
    sent = client.calls[1]["messages"][-1]
    assert sent.get("role") == "user"
    assert sent["content"] == [
        {"type": "tool_result", "tool_use_id": "toolu_denied", "content": DENIED, "is_error": True}
    ], f'A denial is {{"type": "tool_result", "tool_use_id": ..., "content": "{DENIED}", "is_error": True}}.'
    assert result.get("stop") == "end_turn" and result.get("turns") == 2


def test_describe_table_needs_no_approval(fake_client, fake_conn):
    log = Log([])
    client = fake_client([
        tool_response("describe_table", {"table": "LEARN_SNOWFLAKE.RAW.RAW_ORDERS"}),
        text_response("RAW_ORDERS has an ID column."),
    ])
    conn = log.conn(fake_conn)
    _run_agent(client, conn, log.approve)
    print(f"OUTPUT: events {log.events!r}", flush=True)
    assert log.events == [("run", DESCRIBE_SQL)], "Only run_sql asks for approval. describe_table reads metadata and runs straight away."


def test_each_query_in_a_turn_is_approved_on_its_own(fake_client, fake_conn):
    other_sql = "SELECT COUNT(*) AS N FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS WHERE ID > 50"
    both = SimpleNamespace(
        content=[
            SimpleNamespace(type="tool_use", id="toolu_a", name="run_sql", input={"sql": other_sql}),
            SimpleNamespace(type="tool_use", id="toolu_b", name="run_sql", input={"sql": COUNT_SQL}),
        ],
        stop_reason="tool_use",
        usage=SimpleNamespace(input_tokens=100, output_tokens=20),
    )
    log = Log([False, True])
    client = fake_client([both, text_response("99 rows.")])
    _run_agent(client, log.conn(fake_conn), log.approve)
    messages = client.calls[1]["messages"]
    print(f"OUTPUT: events {log.events!r}, results {messages[-1]['content']!r}", flush=True)
    assert log.events == [("approve", other_sql), ("approve", COUNT_SQL), ("run", COUNT_SQL)]
    results = messages[-1]["content"]
    assert [r.get("tool_use_id") for r in results] == ["toolu_a", "toolu_b"], "All results in one user message, in tool_use order."
    assert results[0].get("is_error") is True and results[0].get("content") == DENIED
    assert not results[1].get("is_error")
    assert messages[1]["content"] == both.content, "Append reply.content unchanged as the assistant message."


def test_agent_settings(fake_client, fake_conn, monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "model-from-env")
    log = Log([True])
    client = fake_client([tool_response("run_sql", {"sql": COUNT_SQL}), text_response("99 rows.")])
    result = _run_agent(client, log.conn(fake_conn), log.approve)
    for n, call in enumerate(client.calls, start=1):
        print(f"OUTPUT: call {n}: model={call.get('model')!r} max_tokens={call.get('max_tokens')!r}", flush=True)
        assert call.get("model") == "model-from-env", 'Read model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5") inside run_agent().'
        assert call.get("max_tokens") == 1024, "Pass max_tokens=1024."
        assert call.get("tools") == module.TOOLS and call.get("system") == module.SYSTEM, "Pass tools=TOOLS and system=SYSTEM."
    assert result.get("turns") == 2


def test_max_turns_still_applies(fake_client, fake_conn):
    log = Log([True, True])
    client = fake_client([tool_response("run_sql", {"sql": COUNT_SQL}, tool_id=f"toolu_{n}") for n in range(2)])
    result = _run_agent(client, log.conn(fake_conn), log.approve, max_turns=2)
    print(f"OUTPUT: result {result!r}", flush=True)
    assert result.get("stop") == "max_turns" and result.get("turns") == 2
