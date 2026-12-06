"""Fixed test for exercises/stage4/sql_guard.py. Uses a fake connection: no network,
no Snowflake, no key."""

import importlib
import os

import pytest

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage4.sql_guard"))

COUNT_SQL = "SELECT COUNT(*) AS N FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"

ALLOWED = [
    "SELECT 'drop table x'",
    "select 1 -- delete",
    "WITH x AS (SELECT 1) SELECT * FROM x",
    "show tables",
    'SELECT "DROP" FROM t',
    "select * from t;",
    "EXPLAIN SELECT 1",
    "DESCRIBE TABLE LEARN_SNOWFLAKE.RAW.RAW_ORDERS",
    "desc table t",
    "SELECT updated_at FROM t",
    "SHOW GRANTS TO ROLE LEARN_READER",
    "SELECT 'it''s; DROP TABLE x'",
    "SELECT 1 /* ; DELETE FROM t */",
    "SELECT $$; DROP TABLE x$$",
    "  \n SELECT 1  ;  \n",
]

BLOCKED = [
    ("", "empty"),
    ("   ", "empty"),
    ("-- only a comment", "empty"),
    ("SELECT 1; DROP TABLE x", "statement"),
    ("SELECT 1;;", "statement"),
    ("SHOW TABLES; USE ROLE ACCOUNTADMIN", "statement"),
    ("/* hi */ DELETE FROM t", "first word"),
    ("delete from t", "first word"),
    ("CALL p()", "first word"),
    ("UPDATE t SET a = 1", "first word"),
    ("GRANT ROLE ACCOUNTADMIN TO USER x", "first word"),
    ("EXPLAIN DELETE FROM t", "DELETE"),
    ("WITH d AS (SELECT 1) DELETE FROM t", "DELETE"),
    ("SELECT 1 AS undrop", "UNDROP"),
    ("SELECT 'never closed", "unterminated"),
    ("SELECT 1 /* never closed", "unterminated"),
    ("SELECT 1 // a Snowflake comment '\n; DROP TABLE x; --'", "statement"),
    ("SELECT 'a\\' , ' ; DROP TABLE x; --'", "statement"),
    ("SELECT $$'$$; DROP TABLE x; --'", "statement"),
    ("SELECT 1 ->> COMMENT ON TABLE t IS 'x'", "statement"),
    ("SHOW STAGES ->> REMOVE @s", "statement"),
    ("SELECT 1 ->> SET x = 1", "statement"),
    ("SELECT a$$b FROM t; DROP TABLE x; --$$", "statement"),
]


def _check(sql):
    try:
        result = module.check_sql(sql)
    except NotImplementedError:
        pytest.fail("check_sql() still raises NotImplementedError. Replace the raise with your code.")
    assert isinstance(result, tuple) and len(result) == 2, f"check_sql() returns (allowed, reason), got {result!r}."
    allowed, reason = result
    assert isinstance(allowed, bool) and isinstance(reason, str), f"Return a bool and a str, got {result!r}."
    return allowed, reason


def _guarded(conn, sql, **kwargs):
    try:
        return module.guarded_run_sql(conn, sql, **kwargs)
    except NotImplementedError:
        pytest.fail("guarded_run_sql() still raises NotImplementedError. Replace the raise with your code.")


@pytest.mark.parametrize("sql", ALLOWED)
def test_allowed(sql):
    allowed, reason = _check(sql)
    print(f"OUTPUT: check_sql({sql!r}) returned {(allowed, reason)!r}", flush=True)
    assert allowed, (
        f"{sql!r} is one read-only statement and should be allowed. "
        "Remove comments, strings and quoted names before you look for words, and match whole words only."
    )


@pytest.mark.parametrize("sql, keyword", BLOCKED)
def test_blocked(sql, keyword):
    allowed, reason = _check(sql)
    print(f"OUTPUT: check_sql({sql!r}) returned {(allowed, reason)!r}", flush=True)
    assert not allowed, f"{sql!r} must be blocked."
    assert keyword.lower() in reason.lower(), f"The reason should name the rule broken and mention {keyword!r}; got {reason!r}."


def test_guarded_run_sql_runs_an_allowed_query(fake_conn):
    conn = fake_conn({COUNT_SQL: (["N"], [(99,)])})
    result = _guarded(conn, COUNT_SQL)
    print(f"OUTPUT: guarded_run_sql(conn, {COUNT_SQL!r}) returned {result!r}", flush=True)
    assert conn.executed == [COUNT_SQL], "An allowed query runs once, unchanged, with run_sql."
    assert result == {"columns": ["N"], "rows": [[99]]}, "Return the run_sql result as it is."


def test_guarded_run_sql_passes_the_limit(fake_conn):
    sql = "SELECT ID FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
    conn = fake_conn({sql: (["ID"], [(1,), (2,), (3,)])})
    result = _guarded(conn, sql, limit=2)
    print(f"OUTPUT: guarded_run_sql(..., limit=2) returned {result!r}", flush=True)
    assert result.get("rows") == [[1], [2]], "Pass limit on to run_sql."


def test_guarded_run_sql_blocks_without_touching_the_connection(fake_conn):
    conn = fake_conn({})

    def no_cursor():
        pytest.fail("guarded_run_sql() opened a cursor for a blocked query. Check first, and return before touching conn.")

    conn.cursor = no_cursor
    result = _guarded(conn, "DELETE FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS")
    print(f"OUTPUT: guarded_run_sql(conn, 'DELETE ...') returned {result!r}", flush=True)
    assert conn.executed == []
    assert isinstance(result, dict) and set(result) == {"error"}, 'A blocked query returns {"error": reason} and nothing else.'
    _, reason = _check("DELETE FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS")
    assert result["error"] == reason, "Use the reason from check_sql as the error."
