"""Fixed test for exercises/stage1/system_prompt.py. Uses a fake client: no network, no key."""

import importlib
import os
import re

import pytest

from conftest import text_response

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage1.system_prompt"))

QUESTION = "Count the rows in RAW_ORDERS."
SQL = "SELECT COUNT(*) FROM RAW_ORDERS;"


def _ask(client, question=QUESTION):
    try:
        return module.ask_analyst(client, question)
    except NotImplementedError:
        pytest.fail("ask_analyst() still raises NotImplementedError. Replace the raise with your client.messages.create call.")


def test_system_prompt_sets_the_rules():
    system = getattr(module, "SYSTEM", None)
    print(f"OUTPUT: SYSTEM={system!r}", flush=True)
    assert isinstance(system, str) and system.strip(), "Write the system prompt in SYSTEM."
    text = system.casefold()
    missing = [
        rule
        for rule, ok in [
            ("mention Snowflake", "snowflake" in text),
            ('say "reply with SQL only"', re.search(r"\bsql only\b|\bonly\b[^.!?\n]*\bsql\b", text) is not None),
            ("forbid markdown fences", any(w in text for w in ("markdown", "fence", "```", "code block"))),
            ("forbid any explanation", "explain" in text or "explanation" in text),
        ]
        if not ok
    ]
    assert not missing, f"SYSTEM should {', '.join(missing)}."


def test_ask_analyst_sends_the_system_prompt(fake_client):
    client = fake_client([text_response(SQL)])
    _ask(client)
    print(f"OUTPUT: system={client.calls[0].get('system')!r}", flush=True)
    assert client.calls[0].get("system") == module.SYSTEM, "Pass system=SYSTEM to client.messages.create."


def test_ask_analyst_sends_the_question_as_one_user_message(fake_client):
    client = fake_client([text_response(SQL)])
    _ask(client, "Count the rows in RAW_CUSTOMERS.")
    assert len(client.calls) == 1, "Call client.messages.create exactly once."
    messages = client.calls[0].get("messages")
    print(f"OUTPUT: messages={messages!r}", flush=True)
    assert messages == [{"role": "user", "content": "Count the rows in RAW_CUSTOMERS."}], (
        'Send messages=[{"role": "user", "content": question}]. The system prompt goes in system=, not in messages.'
    )


def test_ask_analyst_reads_the_model_from_agent_model(fake_client, monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "model-from-env")
    client = fake_client([text_response(SQL)])
    _ask(client)
    print(f"OUTPUT: model={client.calls[0].get('model')!r} with AGENT_MODEL=model-from-env", flush=True)
    assert client.calls[0].get("model") == "model-from-env", (
        'Pass model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5"), read inside ask_analyst().'
    )


def test_ask_analyst_returns_plain_sql(fake_client):
    client = fake_client([text_response(f"  {SQL}\n")])
    result = _ask(client)
    print(f"OUTPUT: ask_analyst() returned {result!r}  expected {SQL!r}", flush=True)
    assert result == SQL, "Return the reply text with surrounding whitespace removed. Pass it through strip_fences()."


def test_ask_analyst_removes_markdown_fences(fake_client):
    client = fake_client([text_response(f"```sql\n{SQL}\n```")])
    result = _ask(client)
    print(f"OUTPUT: ask_analyst() returned {result!r} for a fenced reply", flush=True)
    assert result == SQL, "The reply came back inside ``` fences. Return strip_fences(text), not the raw text."
