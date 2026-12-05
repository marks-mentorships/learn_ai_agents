"""Fixed test for exercises/stage2/tool_specs.py. Uses a fake client: no network, no key."""

import importlib
import os

import pytest

from conftest import tool_response

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage2.tool_specs"))

QUESTION = "What columns does LEARN_SNOWFLAKE.RAW.RAW_ORDERS have?"
PICKED = {"table": "LEARN_SNOWFLAKE.RAW.RAW_ORDERS"}
REQUIRED = {"run_sql": "sql", "describe_table": "table"}
WHEN_WORDS = ("first", "when", "don't know", "do not know")


def _tool(name):
    return next((t for t in module.TOOLS if isinstance(t, dict) and t.get("name") == name), None) or {}


def _pick(client, question=QUESTION):
    try:
        return module.pick_tool(client, question)
    except NotImplementedError:
        pytest.fail("pick_tool() still raises NotImplementedError. Replace the raise with your client.messages.create call.")


def _call(fake_client):
    client = fake_client([tool_response("describe_table", dict(PICKED))])
    result = _pick(client)
    assert len(client.calls) == 1, "Call client.messages.create exactly once."
    return client.calls[0], result


def test_tools_are_run_sql_and_describe_table():
    names = [t.get("name") for t in module.TOOLS if isinstance(t, dict)]
    print(f"OUTPUT: TOOLS names: {names!r}", flush=True)
    assert sorted(names) == ["describe_table", "run_sql"], "TOOLS holds two tools, named run_sql and describe_table."


@pytest.mark.parametrize("name", ["run_sql", "describe_table"])
def test_each_tool_schema_requires_its_input(name):
    schema = _tool(name).get("input_schema") or {}
    key = REQUIRED[name]
    properties = schema.get("properties") or {}
    print(f"OUTPUT: {name}: properties={properties!r} required={schema.get('required')!r}", flush=True)
    assert schema.get("type") == "object", f'{name}: input_schema needs "type": "object".'
    assert (properties.get(key) or {}).get("type") == "string", (
        f'{name}: add a property {key!r} with "type": "string" to input_schema.properties.'
    )
    assert schema.get("required") == [key], f"{name}: set required to [{key!r}]."


def test_run_sql_description_says_when_to_use_it():
    text = (_tool("run_sql").get("description") or "").lower()
    print(f"OUTPUT: run_sql description: {text!r}", flush=True)
    assert any(word in text for word in ("select",) + WHEN_WORDS), (
        "run_sql's description should say when to use it: for read-only SELECT queries."
    )
    assert "fully qualified" in text or "learn_snowflake." in text, (
        "run_sql's description should ask for fully qualified table names, such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS."
    )


def test_describe_table_description_says_when_to_use_it():
    text = (_tool("describe_table").get("description") or "").lower()
    print(f"OUTPUT: describe_table description: {text!r}", flush=True)
    assert "column" in text and "type" in text, "describe_table's description should say it returns column names and types."
    assert any(word in text for word in ("before",) + WHEN_WORDS), (
        "describe_table's description should say when to use it: before writing SQL, to look up the columns."
    )


def test_pick_tool_returns_the_name_and_input(fake_client):
    _, result = _call(fake_client)
    print(f"OUTPUT: pick_tool() returned {result!r}", flush=True)
    assert result == {"name": "describe_table", "input": PICKED}, (
        'Return {"name": block.name, "input": block.input} of the tool_use block in reply.content.'
    )


def test_pick_tool_sends_tools_and_tool_choice_any(fake_client):
    call, _ = _call(fake_client)
    print(f"OUTPUT: tools sent: {[t.get('name') for t in call.get('tools') or []]!r} tool_choice={call.get('tool_choice')!r}", flush=True)
    assert call.get("tools") == module.TOOLS, "Pass tools=TOOLS."
    assert call.get("tool_choice") == {"type": "any"}, 'Pass tool_choice={"type": "any"} so Claude must pick one of the tools.'


def test_pick_tool_sends_the_question_and_model(fake_client, monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "model-from-env")
    call, _ = _call(fake_client)
    print(f"OUTPUT: model={call.get('model')!r} max_tokens={call.get('max_tokens')!r} messages={call.get('messages')!r}", flush=True)
    assert call.get("messages") == [{"role": "user", "content": QUESTION}], (
        'Send messages=[{"role": "user", "content": question}].'
    )
    assert call.get("model") == "model-from-env", (
        'Pass model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5"), read inside pick_tool().'
    )
    assert call.get("max_tokens") == 512, "Pass max_tokens=512."
