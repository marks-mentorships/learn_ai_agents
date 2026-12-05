"""Fixed test for exercises/stage1/first_call.py. Uses a fake client: no network, no key."""

import importlib
import os

import pytest

from conftest import text_response

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage1.first_call"))

QUESTION = "Name one Snowflake warehouse size."


def _ask(client, question=QUESTION):
    try:
        return module.ask(client, question)
    except NotImplementedError:
        pytest.fail("ask() still raises NotImplementedError. Replace the raise with your client.messages.create call.")


def test_ask_returns_the_reply_text(fake_client):
    client = fake_client([text_response("X-Small")])
    result = _ask(client)
    print(f"OUTPUT: ask() returned {result!r}  expected 'X-Small'", flush=True)
    assert result == "X-Small", "Return the reply text: the .text of the first text block in reply.content."


def test_ask_makes_exactly_one_call(fake_client):
    client = fake_client([text_response("X-Small")])
    _ask(client)
    print(f"OUTPUT: client.messages.create was called {len(client.calls)} time(s)", flush=True)
    assert len(client.calls) == 1, "Call client.messages.create exactly once."


def test_ask_sends_the_question_as_one_user_message(fake_client):
    client = fake_client([text_response("X-Small")])
    _ask(client, "How big is a Medium warehouse?")
    messages = client.calls[0].get("messages")
    print(f"OUTPUT: messages={messages!r}", flush=True)
    assert messages == [{"role": "user", "content": "How big is a Medium warehouse?"}], (
        'Send messages=[{"role": "user", "content": question}] with the question you were given.'
    )


def test_ask_sets_max_tokens_to_512(fake_client):
    client = fake_client([text_response("X-Small")])
    _ask(client)
    print(f"OUTPUT: max_tokens={client.calls[0].get('max_tokens')!r}", flush=True)
    assert client.calls[0].get("max_tokens") == 512, "Pass max_tokens=512."


def test_ask_reads_the_model_from_agent_model(fake_client, monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "model-from-env")
    client = fake_client([text_response("X-Small")])
    _ask(client)
    print(f"OUTPUT: model={client.calls[0].get('model')!r} with AGENT_MODEL=model-from-env", flush=True)
    assert client.calls[0].get("model") == "model-from-env", (
        'Pass model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5"), read inside ask(), not at import time.'
    )


def test_ask_defaults_to_claude_haiku(fake_client, monkeypatch):
    monkeypatch.delenv("AGENT_MODEL", raising=False)
    client = fake_client([text_response("X-Small")])
    _ask(client)
    print(f"OUTPUT: model={client.calls[0].get('model')!r} with AGENT_MODEL unset", flush=True)
    assert client.calls[0].get("model") == "claude-haiku-5-5", 'Use "claude-haiku-5-5" when AGENT_MODEL is not set.'
