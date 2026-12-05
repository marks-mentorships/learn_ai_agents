"""Fixed test for exercises/stage2/tool_round_trip.py. Uses a fake client and a fake
connection: no network, no Snowflake, no key."""

import importlib
import json
import os
from types import SimpleNamespace

import pytest

from conftest import text_response, tool_response

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage2.tool_round_trip"))

QUESTION = "How many rows are in LEARN_SNOWFLAKE.RAW.RAW_ORDERS?"
COUNT_SQL = "SELECT COUNT(*) AS N FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
DESCRIBE_SQL = "DESCRIBE TABLE LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
RESULTS = {
    COUNT_SQL: (["N"], [(99,)]),
    DESCRIBE_SQL: (["name", "type", "kind", "null?"], [("ID", "NUMBER(38,0)", "COLUMN", "Y"), ("STATUS", "VARCHAR(16777216)", "COLUMN", "Y")]),
}


def _two_tool_response():
    """A first reply that asks for both tools at once, with a text block first."""
    return SimpleNamespace(
        content=[
            SimpleNamespace(type="text", text="I will look at the table and count its rows."),
            SimpleNamespace(type="tool_use", id="toolu_describe", name="describe_table", input={"table": "LEARN_SNOWFLAKE.RAW.RAW_ORDERS"}),
            SimpleNamespace(type="tool_use", id="toolu_count", name="run_sql", input={"sql": COUNT_SQL}),
        ],
        stop_reason="tool_use",
    )


def _answer(client, conn, question=QUESTION):
    try:
        return module.answer(client, conn, question)
    except NotImplementedError:
        pytest.fail("answer() still raises NotImplementedError. Replace the raise with your two client.messages.create calls.")


def _round_trip(fake_client, fake_conn, first=None, final_text="There are 99 rows in RAW_ORDERS."):
    first = first or tool_response("run_sql", {"sql": COUNT_SQL}, tool_id="toolu_count")
    client = fake_client([first, text_response(final_text)])
    conn = fake_conn(RESULTS)
    result = _answer(client, conn)
    assert len(client.calls) == 2, (
        f"Make exactly two calls when the first reply has stop_reason tool_use, got {len(client.calls)}."
    )
    return client, conn, first, result


def _tool_results(call):
    messages = call.get("messages") or []
    assert len(messages) == 3, (
        "The second call sends three messages: the question, the first reply as the assistant message, "
        f"and one user message of tool_result blocks. Got {len(messages)}."
    )
    content = messages[2].get("content")
    assert messages[2].get("role") == "user" and isinstance(content, list), (
        "The third message is {\"role\": \"user\", \"content\": [tool_result blocks]}."
    )
    return content


def test_answer_returns_the_final_text(fake_client, fake_conn):
    _, _, _, result = _round_trip(fake_client, fake_conn, final_text="  There are 99 rows in RAW_ORDERS.\n")
    print(f"OUTPUT: answer() returned {result!r}  expected 'There are 99 rows in RAW_ORDERS.'", flush=True)
    assert result == "There are 99 rows in RAW_ORDERS.", "Return the text of the second reply, with strip()."


def test_answer_joins_every_text_block(fake_client, fake_conn):
    final = SimpleNamespace(
        content=[SimpleNamespace(type="text", text="There are "), SimpleNamespace(type="text", text="99 rows.")],
        stop_reason="end_turn",
    )
    client = fake_client([tool_response("run_sql", {"sql": COUNT_SQL}, tool_id="toolu_count"), final])
    result = _answer(client, fake_conn(RESULTS))
    print(f"OUTPUT: with text blocks 'There are ' and '99 rows.', answer() returned {result!r}", flush=True)
    assert result == "There are 99 rows.", "Join the .text of every text block in the second reply, then strip()."


def test_answer_runs_the_sql_claude_asked_for(fake_client, fake_conn):
    _, conn, _, _ = _round_trip(fake_client, fake_conn)
    print(f"OUTPUT: SQL run on the connection: {conn.executed!r}", flush=True)
    assert conn.executed == [COUNT_SQL], 'For a run_sql block, call run_sql(conn, block.input["sql"]) once.'


def test_answer_sends_the_first_reply_back_as_the_assistant_message(fake_client, fake_conn):
    client, _, first, _ = _round_trip(fake_client, fake_conn)
    messages = client.calls[1].get("messages") or []
    print(f"OUTPUT: second call roles: {[m.get('role') for m in messages]!r}", flush=True)
    assert [m.get("role") for m in messages] == ["user", "assistant", "user"], (
        "The second call's messages are user (question), assistant (first reply), user (tool results), in that order."
    )
    assert messages[0] == {"role": "user", "content": QUESTION}, "The first message is the question, as in the first call."
    assert messages[1].get("content") == first.content, (
        'Send the first reply back unchanged: {"role": "assistant", "content": reply.content}.'
    )


def test_answer_sends_the_tool_result_as_json(fake_client, fake_conn):
    client, _, _, _ = _round_trip(fake_client, fake_conn)
    results = _tool_results(client.calls[1])
    print(f"OUTPUT: tool_result blocks: {results!r}", flush=True)
    assert len(results) == 1 and isinstance(results[0], dict), "Send one tool_result block for the one tool_use block."
    block = results[0]
    assert block.get("type") == "tool_result", 'Each block needs "type": "tool_result".'
    assert block.get("tool_use_id") == "toolu_count", 'Set "tool_use_id" to the id of the tool_use block it answers.'
    content = block.get("content")
    assert isinstance(content, str), 'Set "content" to json.dumps(result), a string.'
    assert json.loads(content) == {"columns": ["N"], "rows": [[99]]}, (
        "content should be json.dumps of what run_sql returned."
    )


def test_answer_runs_every_tool_and_sends_all_results_in_one_message(fake_client, fake_conn):
    client, conn, _, _ = _round_trip(fake_client, fake_conn, first=_two_tool_response())
    results = _tool_results(client.calls[1])
    ids = [r.get("tool_use_id") for r in results if isinstance(r, dict)]
    print(f"OUTPUT: SQL run: {conn.executed!r}  tool_use_ids sent: {ids!r}", flush=True)
    assert conn.executed == [DESCRIBE_SQL, COUNT_SQL], (
        "Run every tool_use block in reply.content, in order: describe_table for one, run_sql for the other. "
        "Skip the text block."
    )
    assert ids == ["toolu_describe", "toolu_count"], (
        "Put one tool_result per tool_use block, all in the same user message, each with its block's id."
    )
    described = json.loads(results[0]["content"])
    assert described == {"columns": [{"name": "ID", "type": "NUMBER(38,0)"}, {"name": "STATUS", "type": "VARCHAR(16777216)"}]}, (
        "The describe_table result should be json.dumps of what describe_table returned."
    )


def test_answer_sends_the_same_tools_and_system_both_times(fake_client, fake_conn, monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "model-from-env")
    client, _, _, _ = _round_trip(fake_client, fake_conn)
    for n, call in enumerate(client.calls, start=1):
        print(f"OUTPUT: call {n}: model={call.get('model')!r} max_tokens={call.get('max_tokens')!r} "
              f"tools={[t.get('name') for t in call.get('tools') or []]!r} tool_choice={call.get('tool_choice')!r}", flush=True)
        assert call.get("tools") == module.TOOLS, f"Call {n}: pass tools=TOOLS."
        assert call.get("system") == module.SYSTEM, f"Call {n}: pass system=SYSTEM."
        assert call.get("tool_choice") in (None, {"type": "auto"}), (
            f"Call {n}: leave tool_choice out so Claude decides whether to call a tool."
        )
        assert call.get("model") == "model-from-env", (
            f'Call {n}: pass model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5"), read inside answer().'
        )
        max_tokens = call.get("max_tokens")
        assert isinstance(max_tokens, int) and max_tokens >= 512, (
            f"Call {n}: pass max_tokens=1024. Claude thinks first, and thinking counts toward max_tokens."
        )
    assert (client.calls[0].get("messages") or [None])[0] == {"role": "user", "content": QUESTION}, (
        'The first call starts with {"role": "user", "content": question}.'
    )


def test_answer_without_a_tool_call_returns_the_text(fake_client, fake_conn):
    client = fake_client([text_response("  I can only answer questions about Snowflake data.  ")])
    conn = fake_conn(RESULTS)
    result = _answer(client, conn, "Hello")
    print(f"OUTPUT: with no tool_use in the first reply, answer() made {len(client.calls)} call(s) and returned {result!r}", flush=True)
    assert len(client.calls) == 1, "If the first reply's stop_reason is not tool_use, do not make a second call."
    assert conn.executed == [], "If Claude asked for no tool, run no SQL."
    assert result == "I can only answer questions about Snowflake data.", "Return the first reply's text, with strip()."
