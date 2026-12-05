"""Fixed test for exercises/stage1/structured_output.py. Uses a fake client: no network, no key."""

import importlib
import os

import pytest

from conftest import tool_response

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage1.structured_output"))

QUESTION = "How many completed orders are in raw_orders?"
PARSED = {"metric": "count of orders", "table": "RAW_ORDERS", "filters": ["status = 'completed'"]}
KEYS = ["metric", "table", "filters"]


def _parse(client, question=QUESTION):
    try:
        return module.parse_question(client, question)
    except NotImplementedError:
        pytest.fail("parse_question() still raises NotImplementedError. Replace the raise with your client.messages.create call.")


def _call(fake_client):
    client = fake_client([tool_response("record_question", dict(PARSED))])
    result = _parse(client)
    assert len(client.calls) == 1, "Call client.messages.create exactly once."
    return client.calls[0], result


def _record_question_tool(call):
    tools = call.get("tools") or []
    return next((t for t in tools if isinstance(t, dict) and t.get("name") == "record_question"), None)


def test_parse_question_returns_the_tool_input(fake_client):
    _, result = _call(fake_client)
    print(f"OUTPUT: parse_question() returned {result!r}", flush=True)
    assert result == PARSED, "Return the .input of the tool_use block in reply.content. It is already a dict."


def test_parse_question_sends_the_record_question_tool(fake_client):
    call, _ = _call(fake_client)
    names = [t.get("name") for t in call.get("tools") or [] if isinstance(t, dict)]
    print(f"OUTPUT: tools sent: {names!r}", flush=True)
    assert _record_question_tool(call), "Pass tools=[RECORD_QUESTION], a tool named record_question."


def test_record_question_schema_has_the_three_fields(fake_client):
    call, _ = _call(fake_client)
    tool = _record_question_tool(call) or {}
    schema = tool.get("input_schema") or {}
    properties = schema.get("properties") or {}
    required = schema.get("required") or []
    print(f"OUTPUT: properties={sorted(properties)!r} required={required!r}", flush=True)
    assert schema.get("type") == "object", 'input_schema needs "type": "object".'
    missing = [k for k in KEYS if k not in properties]
    assert not missing, f"Add these properties to input_schema: {missing}."
    not_required = [k for k in KEYS if k not in required]
    assert not not_required, f"List these keys in input_schema's required: {not_required}."


def test_parse_question_forces_the_tool(fake_client):
    call, _ = _call(fake_client)
    print(f"OUTPUT: tool_choice={call.get('tool_choice')!r}", flush=True)
    assert call.get("tool_choice") == {"type": "tool", "name": "record_question"}, (
        'Force the tool with tool_choice={"type": "tool", "name": "record_question"}.'
    )


def test_parse_question_sends_the_question_and_model(fake_client, monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "model-from-env")
    call, _ = _call(fake_client)
    print(f"OUTPUT: model={call.get('model')!r} messages={call.get('messages')!r}", flush=True)
    assert call.get("messages") == [{"role": "user", "content": QUESTION}], (
        'Send messages=[{"role": "user", "content": question}].'
    )
    assert call.get("model") == "model-from-env", (
        'Pass model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5"), read inside parse_question().'
    )
    assert call.get("max_tokens") == 512, "Pass max_tokens=512."
