"""Shared test helpers: a fake Anthropic client that never touches the network.

`fake_client` returns the FakeClient class. Build a client with the responses it
should hand back, one per `messages.create` call:

    client = fake_client([tool_response("run_sql", {"query": "select 1"}), text_response("done")])

`mcp_session` connects a ClientSession to an MCP server object in memory (no subprocess,
no network). Use it inside `asyncio.run`:

    async def run():
        async with mcp_session(server) as session:
            return await session.list_tools()
"""

from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest
from mcp.client import Client


def text_response(text: str, stop_reason: str = "end_turn", input_tokens: int = 100, output_tokens: int = 20):
    """A response holding one text block, shaped like the SDK's Message."""
    return SimpleNamespace(
        content=[SimpleNamespace(type="text", text=text)],
        stop_reason=stop_reason,
        usage=SimpleNamespace(input_tokens=input_tokens, output_tokens=output_tokens),
    )


def tool_response(
    name: str, input: dict, tool_id: str = "toolu_fake_1", input_tokens: int = 100, output_tokens: int = 20
):
    """A response holding one tool_use block, shaped like the SDK's Message."""
    return SimpleNamespace(
        content=[SimpleNamespace(type="tool_use", id=tool_id, name=name, input=input)],
        stop_reason="tool_use",
        usage=SimpleNamespace(input_tokens=input_tokens, output_tokens=output_tokens),
    )


class _FakeMessages:
    def __init__(self, owner: "FakeClient"):
        self._owner = owner

    def create(self, **kwargs):
        owner = self._owner
        if isinstance(kwargs.get("messages"), list):
            kwargs = {**kwargs, "messages": list(kwargs["messages"])}
        owner.calls.append(kwargs)
        if not owner.responses:
            raise AssertionError("FakeClient ran out of responses")
        return owner.responses.pop(0)


class FakeClient:
    """Stands in for anthropic.Anthropic: `.messages.create(**kwargs)` records kwargs
    in `.calls` and returns the next response from `responses`. `messages` is copied
    when recorded, so a loop that appends to one list still shows what each call sent."""

    def __init__(self, responses: list | None = None):
        self.responses = list(responses or [])
        self.calls: list[dict] = []
        self.messages = _FakeMessages(self)


@pytest.fixture
def fake_client():
    return FakeClient


class FakeCursor:
    """A DB-API cursor over canned results. `execute(sql)` records the SQL on the
    connection and loads the result for it; `description`, `fetchone`, `fetchmany(n)`,
    `fetchall` and `for row in cur` then read from that result."""

    def __init__(self, conn: "FakeConnection"):
        self._conn = conn
        self.description = None
        self._rows: list[tuple] = []
        self.arraysize = 1
        self.closed = False

    def execute(self, sql: str, *args, **kwargs):
        self._conn.executed.append(sql)
        results = self._conn.results
        if callable(results):
            result = results(sql)
        elif sql in results:
            result = results[sql]
        else:
            raise AssertionError(f"FakeConnection has no result for SQL: {sql!r}")
        if isinstance(result, Exception):
            raise result
        columns, rows = result
        self.description = [(name, 0, None, None, None, None, True) for name in columns]
        self._rows = list(rows)
        return self

    def fetchone(self):
        return self._rows.pop(0) if self._rows else None

    def fetchmany(self, size: int | None = None):
        size = self.arraysize if size is None else size
        taken, self._rows = self._rows[:size], self._rows[size:]
        return taken

    def fetchall(self):
        taken, self._rows = self._rows, []
        return taken

    def __iter__(self):
        while self._rows:
            yield self._rows.pop(0)

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False


class FakeConnection:
    """Stands in for a Snowflake connection. `results` maps exact SQL to
    `(column_names, rows)`, or is a callable `sql -> (column_names, rows)`. A stored
    Exception is raised when that SQL is executed. `.executed` lists every SQL string
    run; `.closed` is True after `close()`."""

    def __init__(self, results):
        self.results = results
        self.executed: list[str] = []
        self.closed = False

    def cursor(self):
        return FakeCursor(self)

    def close(self):
        self.closed = True


@pytest.fixture
def fake_conn():
    return FakeConnection


@pytest.fixture
def mcp_session():
    """Factory: `mcp_session(server)` is an async context manager that connects to an
    `MCPServer` (or lowlevel `Server`) in memory and yields the initialized `ClientSession`.
    It uses the SDK's `Client` with mode="legacy", the initialize handshake that a
    `stdio_client` connection performs, so server-to-client requests also work."""

    @asynccontextmanager
    async def connect(server):
        async with Client(server, mode="legacy") as client:
            yield client.session

    return connect
