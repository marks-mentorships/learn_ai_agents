"""Shared test helpers: a fake Anthropic client that never touches the network.

`fake_client` returns the FakeClient class. Build a client with the responses it
should hand back, one per `messages.create` call:

    client = fake_client([tool_response("run_sql", {"query": "select 1"}), text_response("done")])
"""

from types import SimpleNamespace

import pytest


def text_response(text: str, stop_reason: str = "end_turn"):
    """A response holding one text block, shaped like the SDK's Message."""
    return SimpleNamespace(
        content=[SimpleNamespace(type="text", text=text)],
        stop_reason=stop_reason,
    )


def tool_response(name: str, input: dict, tool_id: str = "toolu_fake_1"):
    """A response holding one tool_use block, shaped like the SDK's Message."""
    return SimpleNamespace(
        content=[SimpleNamespace(type="tool_use", id=tool_id, name=name, input=input)],
        stop_reason="tool_use",
    )


class _FakeMessages:
    def __init__(self, owner: "FakeClient"):
        self._owner = owner

    def create(self, **kwargs):
        owner = self._owner
        owner.calls.append(kwargs)
        if not owner.responses:
            raise AssertionError("FakeClient ran out of responses")
        return owner.responses.pop(0)


class FakeClient:
    """Stands in for anthropic.Anthropic: `.messages.create(**kwargs)` records kwargs
    in `.calls` and returns the next response from `responses`."""

    def __init__(self, responses: list | None = None):
        self.responses = list(responses or [])
        self.calls: list[dict] = []
        self.messages = _FakeMessages(self)


@pytest.fixture
def fake_client():
    return FakeClient
