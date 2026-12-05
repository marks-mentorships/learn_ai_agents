"""Fixed test for exercises/stage3/agent_loop.py. Uses a fake client and a fake
connection: no network, no Snowflake, no key."""

import importlib
import json
import os
from types import SimpleNamespace

import pytest

from conftest import text_response, tool_response

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage3.agent_loop"))

QUESTION = "Which payment method has the highest total amount in LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS?"
TABLE = "LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS"
DESCRIBE_SQL = f"DESCRIBE TABLE {TABLE}"
TOTALS_SQL = f"SELECT PAYMENT_METHOD, SUM(AMOUNT) AS TOTAL FROM {TABLE} GROUP BY 1 ORDER BY 2 DESC"
COUNT_SQL = f"SELECT COUNT(*) AS N FROM {TABLE}"
RESULTS = {
    DESCRIBE_SQL: (["name", "type", "kind"], [("ID", "NUMBER(38,0)", "COLUMN"), ("PAYMENT_METHOD", "VARCHAR(16777216)", "COLUMN"), ("AMOUNT", "NUMBER(38,0)", "COLUMN")]),
    TOTALS_SQL: (["PAYMENT_METHOD", "TOTAL"], [("credit_card", 87100), ("bank_transfer", 41100), ("gift_card", 20500), ("coupon", 18500)]),
    COUNT_SQL: (["N"], [(113,)]),
}
FINAL = "credit_card has the highest total, 87100."


def _describe_first():
    """A first reply with a thinking block, a text block and a tool_use block."""
    return SimpleNamespace(
        content=[
            SimpleNamespace(type="thinking", thinking="I need the columns first.", signature="sig-1"),
            SimpleNamespace(type="text", text="I will look at the columns."),
            SimpleNamespace(type="tool_use", id="toolu_describe", name="describe_table", input={"table": TABLE}),
        ],
        stop_reason="tool_use",
    )


def _three_turns():
    return [
        _describe_first(),
        tool_response("run_sql", {"sql": TOTALS_SQL}, tool_id="toolu_totals"),
        text_response(f"  {FINAL}\n"),
    ]


def _run(client, conn, **kwargs):
    try:
        return module.run_agent(client, conn, QUESTION, **kwargs)
    except NotImplementedError:
        pytest.fail("run_agent() still raises NotImplementedError. Replace the raise with your loop.")


def _loop(fake_client, fake_conn, responses=None, **kwargs):
    client = fake_client(responses or _three_turns())
    conn = fake_conn(RESULTS)
    result = _run(client, conn, **kwargs)
    assert isinstance(result, dict), f"run_agent() returns a dict, got {type(result).__name__}."
    return client, conn, result


def _always_tools(n):
    return [tool_response("run_sql", {"sql": COUNT_SQL}, tool_id=f"toolu_{i}") for i in range(n)]


def test_run_agent_loops_until_end_turn(fake_client, fake_conn):
    client, _, result = _loop(fake_client, fake_conn)
    print(f"OUTPUT: run_agent() made {len(client.calls)} calls and returned {result!r}", flush=True)
    assert len(client.calls) == 3, (
        f"Keep calling Claude while stop_reason is tool_use. Two tool turns then a text turn is 3 calls, got {len(client.calls)}."
    )
    assert result.get("stop") == "end_turn", 'When stop_reason is "end_turn", return "stop": "end_turn".'
    assert result.get("turns") == 3, '"turns" counts the calls to Claude: 3 here.'
    assert result.get("answer") == FINAL, 'Set "answer" to the text of the last reply: join the text blocks, then strip().'


def test_run_agent_runs_the_tools_claude_asked_for(fake_client, fake_conn):
    _, conn, _ = _loop(fake_client, fake_conn)
    print(f"OUTPUT: SQL run on the connection: {conn.executed!r}", flush=True)
    assert conn.executed == [DESCRIBE_SQL, TOTALS_SQL], (
        'Run each tool_use block: describe_table(conn, block.input["table"]), then run_sql(conn, block.input["sql"]).'
    )


def test_run_agent_grows_one_conversation(fake_client, fake_conn):
    client, _, _ = _loop(fake_client, fake_conn)
    replies = _three_turns()
    messages = client.calls[-1].get("messages") or []
    roles = [m.get("role") for m in messages]
    print(f"OUTPUT: roles sent on the last call: {roles!r}", flush=True)
    assert roles == ["user", "assistant", "user", "assistant", "user"], (
        "Each turn adds two messages: the reply as an assistant message, then one user message of tool_result blocks."
    )
    assert messages[0] == {"role": "user", "content": QUESTION}, "The conversation starts with the question."
    for n, call in enumerate(client.calls):
        sent = call.get("messages") or []
        assert len(sent) == 1 + 2 * n, f"Call {n + 1} should send {1 + 2 * n} messages, it sent {len(sent)}."
    for at, reply in ((1, replies[0]), (3, replies[1])):
        content = messages[at].get("content")
        assert [b.type for b in content] == [b.type for b in reply.content], (
            'Append each reply unchanged: {"role": "assistant", "content": reply.content}. Keep its thinking and text blocks.'
        )


def test_run_agent_answers_each_tool_use_id(fake_client, fake_conn):
    client, _, _ = _loop(fake_client, fake_conn)
    messages = client.calls[-1].get("messages") or []
    for at in (1, 3):
        asked = [b.id for b in messages[at]["content"] if b.type == "tool_use"]
        results = messages[at + 1].get("content")
        assert isinstance(results, list), "Tool results go in one user message whose content is a list of blocks."
        ids = [r.get("tool_use_id") for r in results if isinstance(r, dict)]
        print(f"OUTPUT: assistant asked {asked!r}, the next user message answered {ids!r}", flush=True)
        assert ids == asked, "Each tool_result carries the id of the tool_use block it answers, in the same order."
        assert all(r.get("type") == "tool_result" for r in results), 'Each block needs "type": "tool_result".'
    totals = json.loads(messages[4]["content"][0]["content"])
    assert totals["rows"][0] == ["credit_card", 87100], "Set content to json.dumps(result) of the tool you ran."


def test_run_agent_puts_every_result_of_a_turn_in_one_message(fake_client, fake_conn):
    both = SimpleNamespace(
        content=[
            SimpleNamespace(type="tool_use", id="toolu_a", name="describe_table", input={"table": TABLE}),
            SimpleNamespace(type="tool_use", id="toolu_b", name="run_sql", input={"sql": TOTALS_SQL}),
        ],
        stop_reason="tool_use",
    )
    client, conn, result = _loop(fake_client, fake_conn, [both, text_response(FINAL)])
    messages = client.calls[1].get("messages") or []
    print(f"OUTPUT: second call roles: {[m.get('role') for m in messages]!r}", flush=True)
    assert [m.get("role") for m in messages] == ["user", "assistant", "user"], (
        "Two tool_use blocks in one reply get one user message with two tool_result blocks, not two messages."
    )
    ids = [r.get("tool_use_id") for r in messages[2]["content"]]
    assert ids == ["toolu_a", "toolu_b"], "Put the results in the order of the tool_use blocks."
    assert conn.executed == [DESCRIBE_SQL, TOTALS_SQL] and result.get("turns") == 2


def test_run_agent_stops_at_max_turns(fake_client, fake_conn):
    client, _, result = _loop(fake_client, fake_conn, _always_tools(6), max_turns=3)
    print(f"OUTPUT: with max_turns=3 and Claude always asking for a tool: {len(client.calls)} calls, {result!r}", flush=True)
    assert len(client.calls) == 3, "Never call Claude more than max_turns times."
    assert result.get("stop") == "max_turns", 'When the turns run out first, return "stop": "max_turns".'
    assert result.get("turns") == 3, '"turns" is the number of calls made.'


def test_run_agent_default_max_turns_is_8(fake_client, fake_conn):
    client, _, result = _loop(fake_client, fake_conn, _always_tools(10))
    print(f"OUTPUT: with no max_turns given: {len(client.calls)} calls, stop {result.get('stop')!r}", flush=True)
    assert len(client.calls) == 8, "max_turns defaults to 8."
    assert result.get("stop") == "max_turns"


def test_run_agent_returns_other_stop_reasons(fake_client, fake_conn):
    client, conn, result = _loop(fake_client, fake_conn, [text_response("I cannot help with that.", stop_reason="refusal")])
    print(f"OUTPUT: with stop_reason refusal: {len(client.calls)} call(s), {result!r}", flush=True)
    assert len(client.calls) == 1 and conn.executed == [], "Only tool_use keeps the loop going."
    assert result.get("stop") == "refusal", 'Any stop_reason other than tool_use ends the loop: return it as "stop".'
    assert result.get("answer") == "I cannot help with that."


def test_run_agent_sends_the_same_settings_every_turn(fake_client, fake_conn, monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "model-from-env")
    client, _, _ = _loop(fake_client, fake_conn)
    for n, call in enumerate(client.calls, start=1):
        print(f"OUTPUT: call {n}: model={call.get('model')!r} max_tokens={call.get('max_tokens')!r} "
              f"tool_choice={call.get('tool_choice')!r}", flush=True)
        assert call.get("model") == "model-from-env", (
            f'Call {n}: pass model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5"), read inside run_agent().'
        )
        assert call.get("max_tokens") == 1024, f"Call {n}: pass max_tokens=1024."
        assert call.get("tools") == module.TOOLS, f"Call {n}: pass tools=TOOLS."
        assert call.get("system") == module.SYSTEM, f"Call {n}: pass system=SYSTEM."
        assert call.get("tool_choice") in (None, {"type": "auto"}), f"Call {n}: leave tool_choice out."
