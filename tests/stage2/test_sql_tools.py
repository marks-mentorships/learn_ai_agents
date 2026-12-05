"""Fixed test for exercises/stage2/sql_tools.py. Uses a fake connection: no Snowflake, no key."""

import datetime
import importlib
import json
import os
from decimal import Decimal

import pytest

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage2.sql_tools"))

COUNT_SQL = "SELECT COUNT(*) AS N FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
ORDERS_SQL = "SELECT ID, ORDER_DATE, STATUS FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
DESCRIBE_SQL = "DESCRIBE TABLE LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
ORDER_ROWS = [(n, f"2018-01-{n:02d}", "completed") for n in range(1, 61)]


@pytest.fixture
def tracking_conn(fake_conn):
    """Builds a fake connection that keeps every cursor it hands out, to check they get closed."""

    def build(results):
        conn = fake_conn(results)
        conn.cursors = []
        make_cursor = conn.cursor

        def cursor():
            cur = make_cursor()
            conn.cursors.append(cur)
            return cur

        conn.cursor = cursor
        return conn

    return build


def _call(func, *args, **kwargs):
    try:
        return func(*args, **kwargs)
    except NotImplementedError:
        pytest.fail(f"{func.__name__}() still raises NotImplementedError. Replace the raise with your code.")


def test_run_sql_returns_columns_and_rows(tracking_conn):
    conn = tracking_conn({COUNT_SQL: (["N"], [(99,)])})
    result = _call(module.run_sql, conn, COUNT_SQL)
    print(f"OUTPUT: run_sql() returned {result!r}  expected {{'columns': ['N'], 'rows': [[99]]}}", flush=True)
    assert conn.executed == [COUNT_SQL], "Run the SQL you were given with cur.execute(sql), once."
    assert isinstance(result, dict), 'Return a dict: {"columns": [...], "rows": [...]}.'
    assert result.get("columns") == ["N"], "columns is the first item of each entry in cur.description."
    assert result.get("rows") == [[99]], "rows is a list of lists: turn each row from fetchmany into a list."


def test_run_sql_stops_at_the_limit(tracking_conn):
    conn = tracking_conn({ORDERS_SQL: (["ID", "ORDER_DATE", "STATUS"], ORDER_ROWS)})
    rows = (_call(module.run_sql, conn, ORDERS_SQL, limit=3) or {}).get("rows") or []
    print(f"OUTPUT: with limit=3, run_sql() returned {len(rows)} row(s)", flush=True)
    assert len(rows) == 3, "Read at most `limit` rows: cur.fetchmany(limit)."


def test_run_sql_defaults_to_50_rows(tracking_conn):
    conn = tracking_conn({ORDERS_SQL: (["ID", "ORDER_DATE", "STATUS"], ORDER_ROWS)})
    rows = (_call(module.run_sql, conn, ORDERS_SQL) or {}).get("rows") or []
    print(f"OUTPUT: with 60 rows available and no limit given, run_sql() returned {len(rows)} row(s)", flush=True)
    assert len(rows) == 50, "Keep limit: int = 50 as the default and pass it to cur.fetchmany(limit)."


def test_run_sql_result_turns_into_json(tracking_conn):
    row = (Decimal("12.50"), datetime.date(2018, 1, 1), datetime.datetime(2018, 1, 1, 9, 30), "completed", 7, None)
    conn = tracking_conn({ORDERS_SQL: (["AMOUNT", "ORDER_DATE", "CREATED_AT", "STATUS", "ID", "NOTE"], [row])})
    result = _call(module.run_sql, conn, ORDERS_SQL)
    assert isinstance(result, dict), 'Return a dict: {"columns": [...], "rows": [...]}.'
    print(f"OUTPUT: rows={result.get('rows')!r}", flush=True)
    try:
        json.dumps(result)
    except TypeError as e:
        pytest.fail(f"json.dumps(result) failed: {e}. Turn Decimal, date and datetime values into str(value).")
    assert result["rows"] == [["12.50", "2018-01-01", "2018-01-01 09:30:00", "completed", 7, None]], (
        "Keep None, str, int, float and bool as they are. Turn anything else into str(value)."
    )


def test_run_sql_closes_the_cursor(tracking_conn):
    conn = tracking_conn({COUNT_SQL: (["N"], [(99,)])})
    _call(module.run_sql, conn, COUNT_SQL)
    print(f"OUTPUT: cursors opened={len(conn.cursors)} closed={[c.closed for c in conn.cursors]}", flush=True)
    assert conn.cursors and all(c.closed for c in conn.cursors), "Close the cursor with cur.close() when you are done."


def test_run_sql_closes_the_cursor_when_the_sql_fails(tracking_conn):
    conn = tracking_conn({COUNT_SQL: RuntimeError("SQL compilation error")})
    with pytest.raises(RuntimeError):
        _call(module.run_sql, conn, COUNT_SQL)
    print(f"OUTPUT: after a failing execute, closed={[c.closed for c in conn.cursors]}", flush=True)
    assert conn.cursors and all(c.closed for c in conn.cursors), (
        "Close the cursor even when execute fails: put cur.close() in a finally block."
    )


def test_describe_table_returns_names_and_types(tracking_conn):
    rows = [("ID", "NUMBER(38,0)", "COLUMN", "Y"), ("ORDER_DATE", "DATE", "COLUMN", "Y"), ("STATUS", "VARCHAR(16777216)", "COLUMN", "Y")]
    conn = tracking_conn({DESCRIBE_SQL: (["name", "type", "kind", "null?"], rows)})
    result = _call(module.describe_table, conn, "LEARN_SNOWFLAKE.RAW.RAW_ORDERS")
    print(f"OUTPUT: describe_table() returned {result!r}", flush=True)
    assert conn.executed == [DESCRIBE_SQL], f'Run exactly "DESCRIBE TABLE {{table}}", got {conn.executed!r}.'
    assert result == {
        "columns": [
            {"name": "ID", "type": "NUMBER(38,0)"},
            {"name": "ORDER_DATE", "type": "DATE"},
            {"name": "STATUS", "type": "VARCHAR(16777216)"},
        ]
    }, 'Return {"columns": [{"name": ..., "type": ...}]}, one entry per row.'
    assert conn.cursors and all(c.closed for c in conn.cursors), "Close the cursor with cur.close() when you are done."


def test_describe_table_reads_columns_by_name(tracking_conn):
    rows = [("COLUMN", "Y", "STATUS", "VARCHAR(16777216)")]
    conn = tracking_conn({DESCRIBE_SQL: (["KIND", "NULL?", "NAME", "TYPE"], rows)})
    result = _call(module.describe_table, conn, "LEARN_SNOWFLAKE.RAW.RAW_ORDERS")
    print(f"OUTPUT: with output columns KIND, NULL?, NAME, TYPE, describe_table() returned {result!r}", flush=True)
    assert result == {"columns": [{"name": "STATUS", "type": "VARCHAR(16777216)"}]}, (
        'Find "name" and "type" in cur.description by name, ignoring case, instead of reading row[0] and row[1].'
    )
