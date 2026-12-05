"""Fixed test for exercises/stage3/stop_conditions.py. Uses a fake client and a fake
connection: no network, no Snowflake, no key."""

import importlib
import os
from types import SimpleNamespace

import pytest

from conftest import text_response, tool_response

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage3.stop_conditions"))

QUESTION = "How many rows are in LEARN_SNOWFLAKE.RAW.RAW_ORDERS?"
TABLE = "LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
COUNT_SQL = f"SELECT COUNT(*) AS N FROM {TABLE}"
DESCRIBE_SQL = f"DESCRIBE TABLE {TABLE}"
RESULTS = {
    COUNT_SQL: (["N"], [(99,)]),
    DESCRIBE_SQL: (["name", "type"], [("ID", "NUMBER(38,0)"), ("STATUS", "VARCHAR(16777216)")]),
}


def _tool_with_text(text, tool_id, name="describe_table", input=None):
    return SimpleNamespace(
        content=[
            SimpleNamespace(type="text", text=text),
            SimpleNamespace(type="tool_use", id=tool_id, name=name, input=input or {"table": TABLE}),
        ],
        stop_reason="tool_use",
    )


def _count(tool_id="toolu_count"):
    return tool_response("run_sql", {"sql": COUNT_SQL}, tool_id=tool_id)


def _run(fake_client, fake_conn, responses, **kwargs):
    client = fake_client(responses)
    conn = fake_conn(RESULTS)
    try:
        result = module.run_agent(client, conn, QUESTION, **kwargs)
    except NotImplementedError:
        pytest.fail("run_agent() still raises NotImplementedError. Replace the raise with your loop.")
    assert isinstance(result, dict), f"run_agent() returns a dict, got {type(result).__name__}."
    return client, conn, result


def test_end_turn_returns_the_answer(fake_client, fake_conn):
    client, conn, result = _run(fake_client, fake_conn, [_count(), text_response(" There are 99 rows. ")])
    print(f"OUTPUT: {len(client.calls)} calls, SQL {conn.executed!r}, result {result!r}", flush=True)
    assert len(client.calls) == 2, "Run the tool, send the result back, and stop when Claude answers in text."
    assert result.get("stop") == "end_turn", 'stop_reason "end_turn" gives "stop": "end_turn".'
    assert result.get("turns") == 2, '"turns" counts the calls to Claude.'
    assert result.get("answer") == "There are 99 rows.", "The answer is the last reply's text, joined and stripped."


def test_max_tokens_stops_with_the_partial_text(fake_client, fake_conn):
    client, _, result = _run(fake_client, fake_conn, [_count(), text_response("There are 99 ro", stop_reason="max_tokens")])
    print(f"OUTPUT: second reply cut off by max_tokens: {len(client.calls)} calls, {result!r}", flush=True)
    assert len(client.calls) == 2, "A reply cut off by max_tokens ends the loop: do not call Claude again."
    assert result.get("stop") == "max_tokens", 'stop_reason "max_tokens" gives "stop": "max_tokens".'
    assert result.get("turns") == 2
    assert result.get("answer") == "There are 99 ro", "Return whatever text the cut-off reply has."


def test_max_tokens_never_runs_a_cut_off_tool_call(fake_client, fake_conn):
    cut = SimpleNamespace(
        content=[
            SimpleNamespace(type="text", text="I will count the rows."),
            SimpleNamespace(type="tool_use", id="toolu_cut", name="run_sql", input={}),
        ],
        stop_reason="max_tokens",
    )
    client, conn, result = _run(fake_client, fake_conn, [cut])
    print(f"OUTPUT: tool_use block in a max_tokens reply: SQL run {conn.executed!r}, result {result!r}", flush=True)
    assert conn.executed == [], "Only stop_reason tool_use means run the tools. A max_tokens reply may hold a cut-off tool call."
    assert len(client.calls) == 1 and result.get("stop") == "max_tokens"


def test_max_turns_returns_the_last_text_seen(fake_client, fake_conn):
    responses = [_tool_with_text("I will look at the columns first.", "toolu_1"), _count("toolu_2"), _count("toolu_3")]
    client, _, result = _run(fake_client, fake_conn, responses, max_turns=2)
    print(f"OUTPUT: max_turns=2, text only in the first reply: {len(client.calls)} calls, {result!r}", flush=True)
    assert len(client.calls) == 2, "Never call Claude more than max_turns times."
    assert result.get("stop") == "max_turns", 'When the turns run out, return "stop": "max_turns".'
    assert result.get("turns") == 2
    assert result.get("answer") == "I will look at the columns first.", (
        "At max_turns, the answer is the last text Claude wrote in any reply, even a reply that also asked for a tool."
    )


def test_max_turns_keeps_the_latest_text(fake_client, fake_conn):
    responses = [
        _tool_with_text("First I check the columns.", "toolu_1"),
        _tool_with_text("Now I count the rows.", "toolu_2", name="run_sql", input={"sql": COUNT_SQL}),
    ]
    _, _, result = _run(fake_client, fake_conn, responses, max_turns=2)
    print(f"OUTPUT: two replies with text: {result!r}", flush=True)
    assert result.get("answer") == "Now I count the rows.", "Keep the most recent text, not the first."


def test_max_turns_with_no_text_returns_empty(fake_client, fake_conn):
    client, _, result = _run(fake_client, fake_conn, [_count(f"toolu_{i}") for i in range(4)], max_turns=3)
    print(f"OUTPUT: three tool-only replies, max_turns=3: {result!r}", flush=True)
    assert len(client.calls) == 3 and result.get("stop") == "max_turns"
    assert result.get("answer") == "", 'If Claude never wrote text, the answer is "".'


def test_default_max_turns_is_8(fake_client, fake_conn):
    client, _, result = _run(fake_client, fake_conn, [_count(f"toolu_{i}") for i in range(10)])
    print(f"OUTPUT: no max_turns given: {len(client.calls)} calls, stop {result.get('stop')!r}", flush=True)
    assert len(client.calls) == 8, "max_turns defaults to 8."
    assert result.get("stop") == "max_turns" and result.get("turns") == 8


def test_every_turn_sends_the_whole_conversation(fake_client, fake_conn, monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "model-from-env")
    client, _, _ = _run(fake_client, fake_conn, [_count("toolu_1"), _count("toolu_2"), text_response("99 rows.")])
    for n, call in enumerate(client.calls):
        sent = call.get("messages") or []
        print(f"OUTPUT: call {n + 1}: {len(sent)} messages, roles {[m.get('role') for m in sent]!r}", flush=True)
        assert len(sent) == 1 + 2 * n, f"Call {n + 1} should send {1 + 2 * n} messages: the question plus two per earlier turn."
        assert call.get("model") == "model-from-env", 'Read model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5") inside run_agent().'
        assert call.get("max_tokens") == 1024 and call.get("tools") == module.TOOLS and call.get("system") == module.SYSTEM, (
            "Every call passes max_tokens=1024, tools=TOOLS and system=SYSTEM."
        )
    last = client.calls[-1]["messages"]
    assert [r.get("tool_use_id") for r in last[4]["content"]] == ["toolu_2"], "Each tool_result answers the tool_use id of its turn."
