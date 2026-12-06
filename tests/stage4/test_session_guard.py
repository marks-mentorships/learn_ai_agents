"""Fixed test for exercises/stage4/session_guard.py. Uses a fake connection: no
network, no Snowflake, no key."""

import importlib
import os

import pytest

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage4.session_guard"))

SETTINGS = [
    "USE ROLE LEARN_READER",
    "USE SECONDARY ROLES NONE",
    "USE WAREHOUSE LEARN_WH",
    "ALTER SESSION SET STATEMENT_TIMEOUT_IN_SECONDS = 30",
    "ALTER SESSION SET QUERY_TAG = 'learn-agent'",
]
CURRENT = "SELECT CURRENT_ROLE(), CURRENT_WAREHOUSE()"
SHOW_TIMEOUT = "SHOW PARAMETERS LIKE 'STATEMENT_TIMEOUT_IN_SECONDS' IN SESSION"
DONE = (["status"], [("Statement executed successfully.",)])


def _norm(sql: str) -> str:
    return " ".join(sql.split()).rstrip(";").strip().upper()


def _conn(fake_conn, role="LEARN_READER", warehouse="LEARN_WH", timeout="30"):
    results = {_norm(sql): DONE for sql in SETTINGS}
    results[_norm(CURRENT)] = (["CURRENT_ROLE()", "CURRENT_WAREHOUSE()"], [(role, warehouse)])
    results[_norm(SHOW_TIMEOUT)] = (
        ["key", "value", "default", "level", "description"],
        [("STATEMENT_TIMEOUT_IN_SECONDS", timeout, "172800", "SESSION", "Timeout in seconds for statements")],
    )

    def answer(sql):
        if _norm(sql) not in results:
            raise AssertionError(f"prepare() ran {sql!r}, which is not one of the statements in the exercise.")
        return results[_norm(sql)]

    return fake_conn(answer)


def _prepare(conn):
    try:
        return module.prepare(conn)
    except NotImplementedError:
        pytest.fail("prepare() still raises NotImplementedError. Replace the raise with your code.")


def test_prepare_sets_role_warehouse_timeout_and_tag_in_order(fake_conn):
    conn = _conn(fake_conn)
    _prepare(conn)
    ran = [_norm(sql) for sql in conn.executed]
    print(f"OUTPUT: prepare() ran {conn.executed!r}", flush=True)
    assert ran[:5] == [_norm(sql) for sql in SETTINGS], (
        "Run the five settings first, in this order: USE ROLE LEARN_READER, USE SECONDARY ROLES NONE, "
        "USE WAREHOUSE LEARN_WH, the statement timeout, then the query tag."
    )
    assert any("'learn-agent'" in sql for sql in conn.executed), "Set QUERY_TAG to 'learn-agent', lowercase, in single quotes."


def test_prepare_reads_the_settings_back(fake_conn):
    conn = _conn(fake_conn)
    result = _prepare(conn)
    print(f"OUTPUT: prepare() returned {result!r}", flush=True)
    ran = [_norm(sql) for sql in conn.executed]
    assert _norm(CURRENT) in ran[5:] and _norm(SHOW_TIMEOUT) in ran[5:], (
        f"After the settings, read them back with {CURRENT} and {SHOW_TIMEOUT}."
    )
    assert result == {"role": "LEARN_READER", "warehouse": "LEARN_WH", "timeout": 30}


def test_prepare_returns_what_snowflake_says(fake_conn):
    conn = _conn(fake_conn, role="PUBLIC", warehouse="OTHER_WH", timeout="45")
    result = _prepare(conn)
    print(f"OUTPUT: with other values read back, prepare() returned {result!r}", flush=True)
    assert result == {"role": "PUBLIC", "warehouse": "OTHER_WH", "timeout": 45}, (
        "Return the values the session reports, not the values you asked for: the point is to check them."
    )


def test_timeout_is_an_int(fake_conn):
    result = _prepare(_conn(fake_conn))
    print(f"OUTPUT: timeout is {result.get('timeout')!r} ({type(result.get('timeout')).__name__})", flush=True)
    assert isinstance(result.get("timeout"), int), (
        'SHOW PARAMETERS returns the value as text, such as "30". Turn it into an int.'
    )
