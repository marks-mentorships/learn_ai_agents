"""Fixed test for exercises/stage5/mcp_client.py. Starts the tiny server
tests/stage5/echo_server.py as a real process and talks to it over stdio: no network,
no Snowflake, no key."""

import importlib
import inspect
import os
import sys
from pathlib import Path

import pytest

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage5.mcp_client"))

ECHO = [sys.executable, str(Path(__file__).resolve().with_name("echo_server.py"))]


def _call(name, arguments):
    try:
        result = module.call_tool(ECHO, name, arguments)
    except NotImplementedError:
        pytest.fail("call_tool() still raises NotImplementedError. Replace the raise with your code.")
    print(f"OUTPUT: call_tool(echo_server, {name!r}, {arguments!r}) returned {result!r}", flush=True)
    assert isinstance(result, dict), f"call_tool() returns a dict, got {type(result).__name__}."
    return result


def test_functions_are_plain_sync_functions():
    for name in ("call_tool", "list_tools"):
        func = getattr(module, name, None)
        assert callable(func), f"Write {name}()."
        assert not inspect.iscoroutinefunction(func), (
            f"{name}() is called without await: make it a plain def that runs the async code with asyncio.run()."
        )


def test_list_tools_returns_the_tool_names():
    try:
        names = module.list_tools(ECHO)
    except NotImplementedError:
        pytest.fail("list_tools() still raises NotImplementedError. Replace the raise with your code.")
    print(f"OUTPUT: list_tools(echo_server) returned {names!r}", flush=True)
    assert isinstance(names, list), f"list_tools() returns a list of names, got {type(names).__name__}."
    assert sorted(names) == ["echo", "fail", "read_env"], "Return tool.name for every tool in session.list_tools().tools."


def test_call_tool_returns_the_text():
    result = _call("echo", {"text": "hello from MCP"})
    assert result == {"is_error": False, "text": "hello from MCP"}, (
        'Return {"is_error": result.is_error, "text": ...}, the text of the result\'s text blocks.'
    )


def test_an_error_result_comes_back_as_is_error():
    result = _call("fail", {"message": "Query blocked: first word DELETE is not allowed"})
    assert result.get("is_error") is True, "Read result.is_error: a tool that fails still returns a result."
    assert "first word DELETE is not allowed" in result.get("text", ""), "The error message is in the result's text."


def test_the_server_gets_your_environment(monkeypatch):
    monkeypatch.setenv("LEARN_MCP_PROBE", "from-the-client")
    result = _call("read_env", {"name": "LEARN_MCP_PROBE"})
    assert result.get("text") == "from-the-client", (
        "Pass env=dict(os.environ) to StdioServerParameters. Without it the server starts with only a few "
        "default variables, and mcp_server.py would not see SNOWFLAKE_CONNECTION."
    )


def test_command_is_split_into_command_and_args(tmp_path):
    copy = tmp_path / "echo copy.py"
    copy.write_text(Path(ECHO[1]).read_text())
    try:
        result = module.call_tool([sys.executable, str(copy)], "echo", {"text": "spaces ok"})
    except NotImplementedError:
        pytest.fail("call_tool() still raises NotImplementedError. Replace the raise with your code.")
    assert result.get("text") == "spaces ok", "Use command[0] as the command and command[1:] as args."
