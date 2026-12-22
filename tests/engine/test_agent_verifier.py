"""Engine tests for AgentVerifier. Stub clients only: nothing here touches the network
or needs ANTHROPIC_API_KEY."""

import os
import subprocess
import textwrap
from types import SimpleNamespace

import pytest
import yaml

from conftest import FakeClient, text_response, tool_response
from verifier import agent
from verifier.agent import AgentVerifier

SOLVED = '''
import os


def say(client):
    reply = client.messages.create(
        model=os.environ["AGENT_MODEL"],
        max_tokens=50,
        messages=[{"role": "user", "content": "hi"}],
    )
    return reply.content[0].text


def pack(client):
    reply = client.messages.create(model=os.environ["AGENT_MODEL"], max_tokens=50, messages=[])
    block = reply.content[0]
    return {"tool": block.name, "n": block.input["n"]}
'''

SCAFFOLD = '''
def say(client):
    raise NotImplementedError("write say")


def pack(client):
    raise NotImplementedError("write pack")
'''

FIXED_TEST = '''
import importlib
import os

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage1.demo"))


class _Client:
    class messages:
        @staticmethod
        def create(**kwargs):
            block = type("B", (), {"type": "text", "text": "hello"})()
            return type("R", (), {"content": [block], "stop_reason": "end_turn"})()


def test_say_returns_the_text():
    assert module.say(_Client()) == "hello"
'''


def make_course(tmp_path, monkeypatch, exercise=SOLVED, fixed_test=FIXED_TEST, live=None, agent_checks=None):
    """Lay out a throwaway course root and point the verifier at it."""
    (tmp_path / "exercises" / "stage1").mkdir(parents=True)
    (tmp_path / "tests" / "stage1").mkdir(parents=True)
    (tmp_path / "exercises" / "stage1" / "demo.py").write_text(textwrap.dedent(exercise))
    (tmp_path / "tests" / "stage1" / "test_demo.py").write_text(textwrap.dedent(fixed_test))
    if agent_checks is None:
        agent_checks = {"fixed": "tests/stage1/test_demo.py", "live": live or []}
    curriculum = {
        "stages": [{
            "id": "stage_1",
            "title": "Stage 1",
            "items": [{
                "id": "demo",
                "type": "exercise",
                "exercise": "exercises/stage1/demo.py",
                "verifier": "agent",
                "agent_checks": agent_checks,
            }],
        }]
    }
    (tmp_path / "curriculum.yaml").write_text(yaml.safe_dump(curriculum))
    monkeypatch.setattr(agent, "ROOT", tmp_path)
    monkeypatch.delenv("EXERCISE_MODULE", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("AGENT_MODEL", raising=False)
    return str(tmp_path / "exercises" / "stage1" / "demo.py")


def by_name(result):
    return {t.name: t for t in result.tests}


def live_tests(result):
    return [t for t in result.tests if t.name.startswith("live call")]


def test_fixed_part_runs_pytest_file(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch)
    result = AgentVerifier(client_factory=lambda: FakeClient()).verify(path)
    assert result.syntax_ok
    assert by_name(result)["test_say_returns_the_text"].passed
    assert result.passed


def test_scaffold_fails_fixed_check(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, exercise=SCAFFOLD)
    result = AgentVerifier(client_factory=lambda: FakeClient()).verify(path)
    assert not result.passed
    assert result.failed_tests
    failed = by_name(result)["test_say_returns_the_text"]
    assert not failed.passed
    assert "NotImplementedError: write say" in failed.message


def test_fixed_check_shows_the_assertion_and_pytest_fail_messages(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, fixed_test='''
        import pytest


        def test_asserts():
            assert 1 == 2, "Write the system prompt in SYSTEM."


        def test_calls_fail():
            pytest.fail("ask_analyst() still raises NotImplementedError.")


        def test_passes():
            assert True
    ''')
    tests = by_name(AgentVerifier(client_factory=lambda: FakeClient()).verify(path))
    assert "Write the system prompt in SYSTEM." in tests["test_asserts"].message
    assert "ask_analyst() still raises NotImplementedError." in tests["test_calls_fail"].message
    assert tests["test_passes"].passed and not tests["test_passes"].message


def test_syntax_error_in_exercise_is_reported(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, exercise="def say(client:\n")
    result = AgentVerifier(client_factory=lambda: FakeClient()).verify(path)
    assert not result.syntax_ok
    assert not result.passed


def test_live_without_key_fails_clearly(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, live=[{"call": "exercises.stage1.demo:say", "expect": {"non_empty": True}}])
    result = AgentVerifier().verify(path)
    assert by_name(result)["test_say_returns_the_text"].passed
    failed = [t for t in result.tests if t.name == "live call"]
    assert len(failed) == 1
    assert not failed[0].passed
    assert ".env" in failed[0].message
    assert "ANTHROPIC_API_KEY" in failed[0].message
    assert not result.passed


def test_key_is_loaded_from_the_course_env_file(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, exercise=SOLVED + "\n\ndef offline(client):\n    return 'ok'\n",
                       live=[{"call": "exercises.stage1.demo:offline", "expect": {"non_empty": True}}])
    (tmp_path / ".env").write_text("ANTHROPIC_API_KEY=sk-ant-not-a-real-key\n")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "placeholder")
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    result = AgentVerifier().verify(path)
    assert result.passed, [(t.name, t.message) for t in result.tests]
    assert os.environ["ANTHROPIC_API_KEY"] == "sk-ant-not-a-real-key"


def _offline_course(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, exercise=SOLVED + "\n\ndef offline(client):\n    return 'ok'\n",
                       live=[{"call": "exercises.stage1.demo:offline", "expect": {"non_empty": True}}])
    monkeypatch.setenv("ANTHROPIC_API_KEY", "placeholder")
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    return path


def test_key_added_to_env_after_an_empty_placeholder_is_seen_without_restart(tmp_path, monkeypatch):
    path = _offline_course(tmp_path, monkeypatch)
    (tmp_path / ".env").write_text("ANTHROPIC_API_KEY=\n")
    first = AgentVerifier().verify(path)
    assert [t.name for t in first.failed_tests] == ["live call"]
    assert not os.environ.get("ANTHROPIC_API_KEY")

    (tmp_path / ".env").write_text("ANTHROPIC_API_KEY=sk-ant-added-later\n")
    second = AgentVerifier().verify(path)
    assert second.passed, [(t.name, t.message) for t in second.tests]
    assert os.environ["ANTHROPIC_API_KEY"] == "sk-ant-added-later"


def test_empty_env_value_does_not_hide_an_exported_key(tmp_path, monkeypatch):
    path = _offline_course(tmp_path, monkeypatch)
    (tmp_path / ".env").write_text("ANTHROPIC_API_KEY=\nAGENT_MODEL=\n")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-exported")
    result = AgentVerifier().verify(path)
    assert result.passed, [(t.name, t.message) for t in result.tests]
    assert os.environ["ANTHROPIC_API_KEY"] == "sk-ant-exported"


@pytest.mark.parametrize(
    "call, response, expect, should_pass",
    [
        ("say", text_response("hello"), {"non_empty": True}, True),
        ("say", text_response("   "), {"non_empty": True}, False),
        ("say", text_response("  SELECT 1"), {"startswith": "SELECT"}, True),
        ("say", text_response("select 1"), {"startswith": "SELECT"}, True),
        ("say", text_response("\n Select count(*)"), {"startswith": " select "}, True),
        ("say", text_response("WITH x AS (select 1)"), {"startswith": "SELECT"}, False),
        ("pack", tool_response("run_sql", {"n": 2}), {"keys": ["tool", "n"]}, True),
        ("pack", tool_response("run_sql", {"n": 2}), {"keys": ["tool", "missing"]}, False),
        ("pack", tool_response("run_sql", {"n": 2}), {"equals": {"tool": "run_sql"}}, True),
        ("pack", tool_response("run_sql", {"n": 2}), {"equals": {"tool": "describe_table"}}, False),
        ("pack", tool_response(" Run_SQL ", {"n": 2}), {"equals": {"tool": "RUN_SQL"}}, True),
        ("pack", tool_response("run_sql", {"n": 2}), {"equals": {"n": 2}}, True),
        ("pack", tool_response("run_sql", {"n": 2}), {"equals": {"n": "2"}}, False),
        ("pack", tool_response("run_sql", {"n": 2}), {"equals": {"tool": "RUN_SQL", "n": 3}}, False),
        ("say", text_response("hello"), {"keys": ["a"]}, False),
        ("say", text_response("hello"), {"matches": "hel"}, False),
    ],
)
def test_live_expectations(tmp_path, monkeypatch, call, response, expect, should_pass):
    path = make_course(tmp_path, monkeypatch, live=[{"call": f"exercises.stage1.demo:{call}", "expect": expect}])
    client = FakeClient([response])
    result = AgentVerifier(client_factory=lambda: client).verify(path)
    live = live_tests(result)
    assert len(live) == 1
    assert live[0].passed is should_pass
    assert len(client.calls) == 1
    if not should_pass:
        assert live[0].message


def test_unknown_expectation_names_the_key(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, live=[{"call": "exercises.stage1.demo:say", "expect": {"matches": "x"}}])
    result = AgentVerifier(client_factory=lambda: FakeClient([text_response("x")])).verify(path)
    assert "matches" in live_tests(result)[0].message


def test_live_call_passes_client_first_then_args_and_sets_model(tmp_path, monkeypatch):
    exercise = '''
    import os


    def probe(client, a, b):
        return {"client": client.marker, "args": [a, b], "model": os.environ["AGENT_MODEL"]}
    '''
    path = make_course(tmp_path, monkeypatch, exercise=exercise, live=[{
        "call": "exercises.stage1.demo:probe",
        "args": ["x", 2],
        "expect": {"equals": {"client": "stub", "args": ["x", 2], "model": "claude-haiku-5-5"}},
    }])
    client = SimpleNamespace(marker="stub")
    # fixed test imports say(), which this exercise lacks, so give it a fixed test that always passes
    (tmp_path / "tests" / "stage1" / "test_demo.py").write_text("def test_ok():\n    assert True\n")
    result = AgentVerifier(client_factory=lambda: client).verify(path)
    assert result.passed, [(t.name, t.message) for t in result.tests]
    assert "AGENT_MODEL" not in os.environ


def test_agent_model_already_set_is_kept(tmp_path, monkeypatch):
    exercise = '''
    import os


    def probe(client):
        return os.environ["AGENT_MODEL"]
    '''
    path = make_course(tmp_path, monkeypatch, exercise=exercise,
                       live=[{"call": "exercises.stage1.demo:probe", "expect": {"startswith": "my-model"}}])
    (tmp_path / "tests" / "stage1" / "test_demo.py").write_text("def test_ok():\n    assert True\n")
    monkeypatch.setenv("AGENT_MODEL", "my-model")
    result = AgentVerifier(client_factory=lambda: SimpleNamespace()).verify(path)
    assert result.passed, [(t.name, t.message) for t in result.tests]


def test_live_skipped_when_fixed_fails(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, exercise=SCAFFOLD,
                       live=[{"call": "exercises.stage1.demo:say", "expect": {"non_empty": True}}])
    built = []
    client = FakeClient([text_response("hello")])

    def factory():
        built.append(1)
        return client

    result = AgentVerifier(client_factory=factory).verify(path)
    assert not result.passed
    assert built == []
    assert client.calls == []
    assert live_tests(result) == []


def test_live_skipped_when_fixed_has_zero_tests(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, fixed_test="# no tests here\n",
                       live=[{"call": "exercises.stage1.demo:say", "expect": {"non_empty": True}}])
    built = []
    result = AgentVerifier(client_factory=lambda: built.append(1) or FakeClient([text_response("hi")])).verify(path)
    assert not result.passed
    assert result.tests
    assert built == []


def test_live_skipped_when_the_fixed_check_dies_after_a_pass(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, fixed_test='''
        import os


        def test_ok():
            assert True


        def test_dies():
            os._exit(3)
    ''', live=[{"call": "exercises.stage1.demo:say", "expect": {"non_empty": True}}])
    client = FakeClient([text_response("hello")])
    result = AgentVerifier(client_factory=lambda: client).verify(path)
    assert not result.passed
    assert "exit code 3" in result.failed_tests[-1].message
    assert client.calls == []


def test_fixed_check_that_never_ends_is_reported(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, live=[{"call": "exercises.stage1.demo:say", "expect": {"non_empty": True}}])

    def too_slow(*args, **kwargs):
        raise subprocess.TimeoutExpired("pytest", 300)

    monkeypatch.setattr(agent, "run_pytest", too_slow)
    client = FakeClient([text_response("hello")])
    result = AgentVerifier(client_factory=lambda: client).verify(path)
    assert "longer than 300 seconds" in result.failed_tests[0].message
    assert client.calls == []


def test_learner_exception_becomes_one_failed_result(tmp_path, monkeypatch):
    exercise = SOLVED + "\n\ndef boom(client):\n    raise RuntimeError('bad idea')\n"
    path = make_course(tmp_path, monkeypatch, exercise=exercise,
                       live=[{"call": "exercises.stage1.demo:boom", "expect": {"non_empty": True}}])
    result = AgentVerifier(client_factory=lambda: FakeClient()).verify(path)
    live = live_tests(result)
    assert len(live) == 1 and not live[0].passed
    assert "RuntimeError" in live[0].message and "bad idea" in live[0].message


def test_sdk_error_becomes_one_failed_result(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, live=[{"call": "exercises.stage1.demo:say", "expect": {"non_empty": True}}])

    class Exploding:
        class messages:
            @staticmethod
            def create(**kwargs):
                raise ConnectionError("network is down")

    result = AgentVerifier(client_factory=lambda: Exploding()).verify(path)
    live = live_tests(result)
    assert len(live) == 1 and not live[0].passed
    assert "network is down" in live[0].message


def test_client_factory_failure_becomes_a_failed_result(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, live=[{"call": "exercises.stage1.demo:say", "expect": {"non_empty": True}}])

    def factory():
        raise ValueError("cannot build client")

    result = AgentVerifier(client_factory=factory).verify(path)
    failed = [t for t in result.tests if t.name == "live call"]
    assert len(failed) == 1 and "cannot build client" in failed[0].message


def test_bad_call_spec_fails_instead_of_raising(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, live=[
        {"call": "exercises.stage1.demo", "expect": {"non_empty": True}},
        {"call": "exercises.stage1.demo:missing", "expect": {"non_empty": True}},
        {"call": "exercises.stage1.nope:say", "expect": {"non_empty": True}},
    ])
    result = AgentVerifier(client_factory=lambda: FakeClient()).verify(path)
    live = live_tests(result)
    assert len(live) == 3
    assert all(not t.passed and t.message for t in live)


def test_edits_are_picked_up_between_verifies(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, live=[{"call": "exercises.stage1.demo:say", "expect": {"startswith": "hello"}}])
    verifier = AgentVerifier(client_factory=lambda: FakeClient([text_response("nope")]))
    assert not verifier.verify(path).passed

    edited = SOLVED.replace("return reply.content[0].text", "return 'hello ' + reply.content[0].text")
    (tmp_path / "exercises" / "stage1" / "demo.py").write_text(edited)
    (tmp_path / "tests" / "stage1" / "test_demo.py").write_text("def test_ok():\n    assert True\n")
    verifier = AgentVerifier(client_factory=lambda: FakeClient([text_response("world")]))
    assert verifier.verify(path).passed


def test_missing_agent_checks_fails_clearly(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, agent_checks={})
    result = AgentVerifier(client_factory=lambda: FakeClient()).verify(path)
    assert not result.passed
    assert result.tests and "agent_checks" in result.tests[0].message


def test_import_error_in_learner_module_shows_the_exception(tmp_path, monkeypatch):
    exercise = '''
    raise ImportError("cannot import name 'frobnicate' from 'nowhere'")
    '''
    path = make_course(tmp_path, monkeypatch, exercise=exercise,
                       live=[{"call": "exercises.stage1.demo:say", "expect": {"non_empty": True}}])
    built = []
    result = AgentVerifier(client_factory=lambda: built.append(1) or FakeClient()).verify(path)
    assert not result.passed
    assert len(result.tests) == 1
    assert "ImportError" in result.tests[0].message
    assert "frobnicate" in result.tests[0].message
    assert built == []


def test_name_error_at_top_level_shows_the_exception(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, exercise="value = undefined_thing\n")
    result = AgentVerifier(client_factory=lambda: FakeClient()).verify(path)
    assert not result.passed
    assert "NameError" in result.tests[0].message
    assert "undefined_thing" in result.tests[0].message


def test_agent_model_from_env_file_is_used(tmp_path, monkeypatch):
    exercise = '''
    import os


    def probe(client):
        return os.environ["AGENT_MODEL"]
    '''
    path = make_course(tmp_path, monkeypatch, exercise=exercise,
                       live=[{"call": "exercises.stage1.demo:probe", "expect": {"startswith": "model-from-env-file"}}])
    (tmp_path / "tests" / "stage1" / "test_demo.py").write_text("def test_ok():\n    assert True\n")
    (tmp_path / ".env").write_text("ANTHROPIC_API_KEY=sk-ant-not-a-real-key\nAGENT_MODEL=model-from-env-file\n")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "placeholder")
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    monkeypatch.setenv("AGENT_MODEL", "placeholder")
    monkeypatch.delenv("AGENT_MODEL")
    result = AgentVerifier().verify(path)
    assert result.passed, [(t.name, t.message) for t in result.tests]


@pytest.mark.parametrize("expect", [{"equals": "x"}, {"keys": 5}, {"equals": {"a": 1}, "startswith": 3}])
def test_bad_expectation_value_fails_instead_of_raising(tmp_path, monkeypatch, expect):
    path = make_course(tmp_path, monkeypatch, live=[{"call": "exercises.stage1.demo:pack", "expect": expect}])
    client = FakeClient([tool_response("run_sql", {"n": 2})])
    result = AgentVerifier(client_factory=lambda: client).verify(path)
    live = live_tests(result)
    assert len(live) == 1 and not live[0].passed and live[0].message


def test_result_with_raising_eq_and_repr_fails_instead_of_raising(tmp_path, monkeypatch):
    exercise = '''
    class Nasty:
        def __eq__(self, other):
            raise RuntimeError("no comparing")

        def __repr__(self):
            raise RuntimeError("no repr")


    def nasty(client):
        return {"a": Nasty()}
    '''
    path = make_course(tmp_path, monkeypatch, exercise=exercise,
                       live=[{"call": "exercises.stage1.demo:nasty", "expect": {"equals": {"a": 1}}}])
    (tmp_path / "tests" / "stage1" / "test_demo.py").write_text("def test_ok():\n    assert True\n")
    result = AgentVerifier(client_factory=lambda: FakeClient()).verify(path)
    live = live_tests(result)
    assert len(live) == 1 and not live[0].passed


def test_missing_exercise_file_fails_instead_of_raising(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch)
    os.remove(path)
    result = AgentVerifier(client_factory=lambda: FakeClient()).verify(path)
    assert not result.passed


def test_unreadable_exercise_file_fails_instead_of_raising(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch)
    with open(path, "wb") as f:
        f.write(b"\xff\xfe\x00bad bytes")
    result = AgentVerifier(client_factory=lambda: FakeClient()).verify(path)
    assert not result.passed


def test_fresh_import_drops_every_submodule_of_the_top_level_package(tmp_path, monkeypatch):
    import sys

    from verifier.agent import _fresh_import

    path = make_course(tmp_path, monkeypatch)
    stale = SimpleNamespace()
    monkeypatch.setitem(sys.modules, "exercises.stage1.helper", stale)
    monkeypatch.setitem(sys.modules, "exercises_other", stale)
    _fresh_import("exercises.stage1.demo")
    assert sys.modules.get("exercises.stage1.helper") is not stale
    assert sys.modules.get("exercises_other") is stale


def test_exported_exercise_module_does_not_redirect_the_check(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, exercise=SCAFFOLD)
    monkeypatch.setenv("EXERCISE_MODULE", "exercises.stage1.reference_solution")
    (tmp_path / "exercises" / "stage1" / "reference_solution.py").write_text(textwrap.dedent(SOLVED))
    result = AgentVerifier(client_factory=lambda: FakeClient()).verify(path)
    assert not by_name(result)["test_say_returns_the_text"].passed
    assert not result.passed


def test_fixed_subprocess_does_not_see_the_api_key(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, fixed_test='''
        import os


        def test_no_key_in_env():
            assert "ANTHROPIC_API_KEY" not in os.environ
            assert "EXERCISE_MODULE" not in os.environ
    ''')
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-secret")
    monkeypatch.setenv("EXERCISE_MODULE", "whatever")
    result = AgentVerifier(client_factory=lambda: FakeClient()).verify(path)
    assert result.passed, [(t.name, t.message) for t in result.tests]


def test_default_client_is_built_with_timeout_and_one_retry(tmp_path, monkeypatch):
    import anthropic

    seen = {}

    class Spy:
        def __init__(self, **kwargs):
            seen.update(kwargs)

    monkeypatch.setattr(anthropic, "Anthropic", Spy)
    exercise = SOLVED + "\n\ndef offline(client):\n    return 'ok'\n"
    path = make_course(tmp_path, monkeypatch, exercise=exercise,
                       live=[{"call": "exercises.stage1.demo:offline", "expect": {"non_empty": True}}])
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-not-a-real-key")
    result = AgentVerifier().verify(path)
    assert result.passed, [(t.name, t.message) for t in result.tests]
    assert seen == {"timeout": 60, "max_retries": 1}


# ---- live-call resources (`with`), `contains`, and the fake_conn fixture ----

DB_EXERCISE = '''
def both(client, conn, n):
    cur = conn.cursor()
    cur.execute("select 1")
    return {"client": client.marker, "n": n, "col": cur.description[0][0], "rows": cur.fetchall()}


def swapped(conn, client):
    return {"first_is_conn": hasattr(conn, "cursor"), "second": client.marker}


def db_only(conn, n):
    cur = conn.cursor()
    cur.execute("select 1")
    return f"row {cur.fetchone()[0] + n}"


def no_resources(a):
    return a


def blow_up(conn):
    raise RuntimeError("learner bug")
'''


def _db_course(tmp_path, monkeypatch, live):
    path = make_course(tmp_path, monkeypatch, exercise=DB_EXERCISE, live=live)
    (tmp_path / "tests" / "stage1" / "test_demo.py").write_text("def test_ok():\n    assert True\n")
    return path


def test_live_with_client_and_snowflake_passes_both_in_order(tmp_path, monkeypatch, fake_conn):
    path = _db_course(tmp_path, monkeypatch, live=[
        {"call": "exercises.stage1.demo:both", "with": ["client", "snowflake"], "args": [7],
         "expect": {"equals": {"client": "stub", "n": 7, "col": "ONE"}}},
        {"call": "exercises.stage1.demo:swapped", "with": ["snowflake", "client"],
         "expect": {"equals": {"first_is_conn": True, "second": "stub"}}},
    ])
    conn = fake_conn({"select 1": (["ONE"], [(1,)])})
    result = AgentVerifier(client_factory=lambda: SimpleNamespace(marker="stub"),
                           snowflake_factory=lambda: conn).verify(path)
    assert result.passed, [(t.name, t.message) for t in result.tests]
    assert len(live_tests(result)) == 2
    assert conn.executed == ["select 1"]


def test_live_without_client_needs_no_key(tmp_path, monkeypatch, fake_conn):
    live = [{"call": "exercises.stage1.demo:db_only", "with": ["snowflake"], "args": [4], "expect": {"startswith": "row 5"}},
            {"call": "exercises.stage1.demo:no_resources", "with": [], "args": ["hi"], "expect": {"startswith": "hi"}}]
    path = _db_course(tmp_path, monkeypatch, live=live)
    conn = fake_conn({"select 1": (["ONE"], [(1,)])})
    result = AgentVerifier(snowflake_factory=lambda: conn).verify(path)
    assert result.passed, [(t.name, t.message) for t in result.tests]
    assert len(live_tests(result)) == 2
    assert not os.environ.get("ANTHROPIC_API_KEY")


def test_live_snowflake_connect_failure_is_one_clear_test(tmp_path, monkeypatch):
    live = [
        {"call": "exercises.stage1.demo:db_only", "with": ["snowflake"], "args": [1], "expect": {"non_empty": True}},
        {"call": "exercises.stage1.demo:swapped", "with": ["snowflake", "client"], "expect": {"keys": ["second"]}},
        {"call": "exercises.stage1.demo:no_resources", "with": [], "args": ["ok"], "expect": {"startswith": "ok"}},
    ]
    path = _db_course(tmp_path, monkeypatch, live)
    monkeypatch.setenv("SNOWFLAKE_CONNECTION", "mine")

    def refuse():
        raise OSError("account not found")

    result = AgentVerifier(client_factory=lambda: SimpleNamespace(marker="stub"), snowflake_factory=refuse).verify(path)
    failed = [t for t in live_tests(result) if not t.passed]
    assert len(failed) == 1
    assert "connections.toml" in failed[0].message
    assert "[mine]" in failed[0].message
    assert "account not found" in failed[0].message
    passed = [t for t in live_tests(result) if t.passed]
    assert [t.name for t in passed] == ["live call: exercises.stage1.demo:no_resources"]


def test_snowflake_connect_uses_the_named_connection_by_default(tmp_path, monkeypatch):
    snowflake_connector = pytest.importorskip("snowflake.connector")
    seen = []

    def spy(**kwargs):
        seen.append(kwargs)
        raise OSError("stop here")

    monkeypatch.setattr(snowflake_connector, "connect", spy)
    live = [{"call": "exercises.stage1.demo:db_only", "with": ["snowflake"], "args": [1], "expect": {"non_empty": True}}]
    path = _db_course(tmp_path, monkeypatch, live)
    monkeypatch.delenv("SNOWFLAKE_CONNECTION", raising=False)
    AgentVerifier().verify(path)
    monkeypatch.setenv("SNOWFLAKE_CONNECTION", "other")
    AgentVerifier().verify(path)
    assert seen == [{"connection_name": "learn"}, {"connection_name": "other"}]


def test_snowflake_connection_closed_after_verify(tmp_path, monkeypatch, fake_conn):
    live = [{"call": "exercises.stage1.demo:db_only", "with": ["snowflake"], "args": [1], "expect": {"non_empty": True}}]
    path = _db_course(tmp_path, monkeypatch, live)
    conn = fake_conn({"select 1": (["ONE"], [(1,)])})
    AgentVerifier(snowflake_factory=lambda: conn).verify(path)
    assert conn.closed


def test_snowflake_connection_closed_when_the_learner_call_raises(tmp_path, monkeypatch, fake_conn):
    path = _db_course(tmp_path, monkeypatch, [
        {"call": "exercises.stage1.demo:blow_up", "with": ["snowflake"], "expect": {"non_empty": True}}])
    conn = fake_conn({})
    result = AgentVerifier(snowflake_factory=lambda: conn).verify(path)
    assert conn.closed
    assert "learner bug" in live_tests(result)[0].message


def test_snowflake_close_error_does_not_escape(tmp_path, monkeypatch, fake_conn):
    live = [{"call": "exercises.stage1.demo:db_only", "with": ["snowflake"], "args": [1], "expect": {"non_empty": True}}]
    path = _db_course(tmp_path, monkeypatch, live)
    conn = fake_conn({"select 1": (["ONE"], [(1,)])})

    def bad_close():
        raise RuntimeError("close failed")

    conn.close = bad_close
    result = AgentVerifier(snowflake_factory=lambda: conn).verify(path)
    assert len(live_tests(result)) == 1


def test_snowflake_not_opened_when_fixed_part_fails(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, exercise=SCAFFOLD, live=[
        {"call": "exercises.stage1.demo:say", "with": ["snowflake"], "expect": {"non_empty": True}}])
    built = []
    result = AgentVerifier(snowflake_factory=lambda: built.append(1)).verify(path)
    assert not result.passed
    assert built == []
    assert live_tests(result) == []


def test_snowflake_not_opened_when_no_spec_lists_it(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch, live=[
        {"call": "exercises.stage1.demo:say", "expect": {"non_empty": True}}])
    built = []
    result = AgentVerifier(client_factory=lambda: FakeClient([text_response("hi")]),
                           snowflake_factory=lambda: built.append(1)).verify(path)
    assert result.passed
    assert built == []


@pytest.mark.parametrize(
    "with_value, fragment",
    [
        (["client", "oracle"], "oracle"),
        (["client", "client"], "client"),
        (["snowflake", "snowflake"], "snowflake"),
        ("client", "list"),
    ],
)
def test_unknown_with_entry_fails_clearly(tmp_path, monkeypatch, with_value, fragment):
    path = make_course(tmp_path, monkeypatch, live=[
        {"call": "exercises.stage1.demo:say", "with": with_value, "expect": {"non_empty": True}}])
    built = []
    result = AgentVerifier(client_factory=lambda: built.append(1) or FakeClient([text_response("hi")]),
                           snowflake_factory=lambda: built.append(2)).verify(path)
    failed = [t for t in live_tests(result) if not t.passed]
    assert len(failed) == 1
    assert fragment in failed[0].message
    assert "with" in failed[0].message
    assert built == []
    assert not result.passed


@pytest.mark.parametrize(
    "result_value, expect, should_pass",
    [
        ("The answer is 99.", {"contains": "ANSWER"}, True),
        ("The answer is 99.", {"contains": "missing"}, False),
        (["The answer"], {"contains": "answer"}, False),
        ({"a": "Total Revenue", "b": "x"}, {"contains": {"a": "revenue"}}, True),
        ({"a": "Total Revenue", "b": "x"}, {"contains": {"a": "revenue", "b": "y"}}, False),
        ({"a": "Total Revenue"}, {"contains": {"zzz": "revenue"}}, False),
        ({"answer": "it is 99"}, {"contains": {"answer": 99}}, True),
        ({"answer": 99}, {"contains": {"answer": 99}}, False),
        ("it is 99", {"contains": 99}, True),
        ("text", {"contains": {"a": "t"}}, False),
        ({"a": "t"}, {"contains": ["t"]}, False),
    ],
)
def test_contains_on_string_and_dict(result_value, expect, should_pass):
    from verifier.agent import _check_expectation

    passed, message = _check_expectation(result_value, expect)
    assert passed is should_pass
    if not should_pass:
        assert message


def test_contains_failure_message_shows_what_was_found():
    from verifier.agent import _check_expectation

    passed, message = _check_expectation({"a": "Total Revenue"}, {"contains": {"a": "profit"}})
    assert not passed
    assert "profit" in message and "Total Revenue" in message


def test_at_least_passes_when_equal_or_more():
    from decimal import Decimal

    from verifier.agent import _check_expectation

    assert _check_expectation({"rows": 5}, {"at_least": {"rows": 5}}) == (True, "")
    assert _check_expectation({"rows": 7.5, "n": Decimal("3")}, {"at_least": {"rows": 7, "n": 2}})[0]
    assert _check_expectation({"rows": 5, "tool": "x"}, {"at_least": {"rows": 1}, "equals": {"tool": "x"}})[0]


def test_at_least_fails_with_actual_value():
    from verifier.agent import _check_expectation

    passed, message = _check_expectation({"a": 9, "rows": 2}, {"at_least": {"a": 1, "rows": 3}})
    assert not passed
    assert message == "expected rows >= 3, got 2"


def test_at_least_rejects_bool_and_missing():
    from verifier.agent import _check_expectation

    assert _check_expectation({"ok": True}, {"at_least": {"ok": 1}}) == (False, "expected ok >= 1, got True")
    assert _check_expectation({"rows": "9"}, {"at_least": {"rows": 1}}) == (False, "expected rows >= 1, got '9'")
    assert _check_expectation({"a": 1}, {"at_least": {"rows": 1}}) == (False, "expected rows >= 1, got '<missing>'")


@pytest.mark.parametrize("result_value", ["5", [5], 5])
def test_at_least_needs_a_dict(result_value):
    from verifier.agent import _check_expectation

    passed, message = _check_expectation(result_value, {"at_least": {"rows": 1}})
    assert not passed
    assert "expected a dict" in message


def test_fake_conn_behaves_like_a_cursor(fake_conn):
    boom = RuntimeError("table does not exist")
    conn = fake_conn({
        "select a, b from t": (["A", "B"], [(1, "x"), (2, "y"), (3, "z")]),
        "select bad": boom,
    })
    cur = conn.cursor()
    assert cur.description is None
    cur.execute("select a, b from t")
    assert [d[0] for d in cur.description] == ["A", "B"]
    assert all(len(d) == 7 for d in cur.description)
    assert cur.fetchone() == (1, "x")
    assert cur.fetchmany(1) == [(2, "y")]
    assert cur.fetchall() == [(3, "z")]
    assert cur.fetchall() == []
    assert cur.fetchone() is None
    with pytest.raises(RuntimeError, match="does not exist"):
        cur.execute("select bad")
    with pytest.raises(AssertionError):
        cur.execute("select unknown")
    assert conn.executed == ["select a, b from t", "select bad", "select unknown"]
    cur.close()
    assert cur.closed
    with conn.cursor() as ctx_cur:
        ctx_cur.execute("select a, b from t")
    assert ctx_cur.closed
    assert not conn.closed
    conn.close()
    assert conn.closed


def test_fake_cursor_iterates_the_remaining_rows(fake_conn):
    conn = fake_conn({"select a from t": (["A"], [(1,), (2,), (3,)])})
    cur = conn.cursor()
    cur.execute("select a from t")
    assert cur.fetchone() == (1,)
    assert [row for row in cur] == [(2,), (3,)]
    assert list(cur) == []
    assert cur.fetchall() == []


def test_fake_conn_accepts_a_callable(fake_conn):
    def respond(sql):
        if "fail" in sql:
            return ValueError("nope")
        return (["SQL"], [(sql,)])

    conn = fake_conn(respond)
    cur = conn.cursor()
    cur.execute("select 5")
    assert cur.fetchall() == [("select 5",)]
    with pytest.raises(ValueError):
        cur.execute("select fail")
    assert conn.executed == ["select 5", "select fail"]
