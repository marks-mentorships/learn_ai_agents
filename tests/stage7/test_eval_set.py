"""Fixed test for exercises/stage7/eval_set.py. Uses a fake connection: no network,
no Snowflake, no key."""

import importlib
import os
from decimal import Decimal

import pytest

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage7.eval_set"))

ORDER_COUNT_SQL = "SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"


def _norm(sql: str) -> str:
    return " ".join(sql.split()).rstrip(";").strip().upper()


def _build(conn, cases=None):
    try:
        return module.build_cases(conn) if cases is None else module.build_cases(conn, cases)
    except NotImplementedError:
        pytest.fail("build_cases() still raises NotImplementedError. Replace the raise with your code.")


def test_cases_have_the_right_shape():
    cases = module.CASES
    print(f"OUTPUT: {len(cases)} cases, ids {[c.get('id') for c in cases]!r}", flush=True)
    assert isinstance(cases, list) and len(cases) >= 5, "Write at least 5 cases in CASES."
    for case in cases:
        assert isinstance(case, dict) and {"id", "question", "sql"} <= set(case), 'Every case is {"id", "question", "sql"}.'
        for key in ("id", "question", "sql"):
            assert isinstance(case[key], str) and case[key].strip(), f"Case {case.get('id')!r}: {key} must be a non-empty string."
        assert "LEARN_SNOWFLAKE.RAW" in case["sql"].upper(), f"Case {case['id']!r}: ask about LEARN_SNOWFLAKE.RAW."
        allowed, reason = module.check_sql(case["sql"])
        assert allowed, f"Case {case['id']!r}: check_sql blocks its sql ({reason})."


def test_case_ids_are_unique_and_include_the_two_required():
    ids = [case["id"] for case in module.CASES]
    print(f"OUTPUT: ids {ids!r}", flush=True)
    assert len(ids) == len(set(ids)), "Every id must be unique."
    assert "order_count" in ids and "completed_orders" in ids, "Include the ids order_count and completed_orders."
    order_count = next(case for case in module.CASES if case["id"] == "order_count")
    assert _norm(order_count["sql"]) == _norm(ORDER_COUNT_SQL), f"order_count runs {ORDER_COUNT_SQL}."


def test_build_cases_runs_every_sql_and_adds_expected(fake_conn):
    conn = fake_conn(lambda sql: (["N"], [(42,)]))
    built = _build(conn)
    print(f"OUTPUT: built {[(c['id'], c.get('expected')) for c in built]!r}", flush=True)
    assert [c["id"] for c in built] == [c["id"] for c in module.CASES], "Return the cases in the same order."
    assert [c["expected"] for c in built] == [42] * len(module.CASES)
    assert conn.executed == [c["sql"] for c in module.CASES], "Run each case's sql once, as written."
    for built_case, case in zip(built, module.CASES):
        assert all(built_case[key] == case[key] for key in ("id", "question", "sql")), "Keep id, question and sql as they were."


def test_expected_is_the_first_cell_of_the_first_row(fake_conn):
    cases = [
        {"id": "first", "question": "q1", "sql": "SELECT 7, 8 FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"},
        {"id": "text", "question": "q2", "sql": "SELECT 'completed', 1 FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"},
        {"id": "money", "question": "q3", "sql": "SELECT SUM(AMOUNT) / 100 FROM LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS"},
        {"id": "cents", "question": "q6", "sql": "SELECT SUM(AMOUNT) / 1000 FROM LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS"},
        {"id": "none", "question": "q4", "sql": "SELECT NULL FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"},
        {"id": "empty", "question": "q5", "sql": "SELECT ID FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS WHERE 1 = 0"},
    ]
    results = {
        cases[0]["sql"]: (["A", "B"], [(7, 8), (9, 10)]),
        cases[1]["sql"]: (["A", "B"], [("completed", 1)]),
        cases[2]["sql"]: (["S"], [(Decimal("871.00"),)]),
        cases[3]["sql"]: (["N"], [(Decimal("87.100"),)]),
        cases[4]["sql"]: (["N"], [(None,)]),
        cases[5]["sql"]: (["ID"], []),
    }
    built = _build(fake_conn(results), cases)
    print(f"OUTPUT: expected {[(c['id'], c['expected']) for c in built]!r}", flush=True)
    expected = [c["expected"] for c in built]
    assert expected == [7, "completed", 871, 87.1, None, None], (
        "expected is the first column of the first row; a Decimal becomes an int when whole and a float otherwise; None if there is no row."
    )
    assert type(expected[2]) is int and type(expected[3]) is float, "Convert a Decimal to a number, not to text."


def test_a_blocked_sql_raises_naming_the_case(fake_conn):
    cases = [
        {"id": "fine", "question": "q", "sql": ORDER_COUNT_SQL},
        {"id": "sneaky_delete", "question": "q", "sql": "DELETE FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"},
    ]
    conn = fake_conn({ORDER_COUNT_SQL: (["N"], [(99,)])})
    with pytest.raises(ValueError) as caught:
        _build(conn, cases)
    print(f"OUTPUT: ValueError({caught.value}), SQL run {conn.executed!r}", flush=True)
    assert "sneaky_delete" in str(caught.value), "Name the case id in the ValueError."
    assert all("DELETE" not in sql for sql in conn.executed), "A blocked sql must never reach Snowflake."


def test_summary_reports_the_case_count_and_order_count(fake_conn):
    settings = ("USE ", "ALTER SESSION")

    def answer(sql):
        text = _norm(sql)
        if text.startswith(settings):
            return (["status"], [("Statement executed successfully.",)])
        if text.startswith("SELECT CURRENT_ROLE"):
            return (["R", "W"], [("LEARN_READER", "LEARN_WH")])
        if text.startswith("SHOW PARAMETERS"):
            return (["key", "value"], [("STATEMENT_TIMEOUT_IN_SECONDS", "30")])
        return (["N"], [(99 if text == _norm(ORDER_COUNT_SQL) else 5,)])

    result = module.summary(fake_conn(answer)) if hasattr(module, "summary") else {}
    print(f"OUTPUT: summary {result!r}", flush=True)
    assert result.get("order_count") == 99 and result.get("cases") == len(module.CASES)
