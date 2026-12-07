"""Fixed test for exercises/stage8/analyst_eval.py. Uses a stub agent and a fake
connection: no network, no Snowflake, no key."""

import importlib
import os
import re

import pytest

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage8.analyst_eval"))

SETTINGS = ("USE ", "ALTER SESSION")


def _norm(sql: str) -> str:
    return " ".join(sql.split()).rstrip(";").strip().upper()


def _evaluate(client, conn):
    try:
        return module.evaluate(client, conn)
    except NotImplementedError:
        pytest.fail("evaluate() still raises NotImplementedError. Replace the raise with your code.")


def _conn(fake_conn):
    """A fake connection: session setup answers as usual, case n has the true answer 100 + n."""
    values = {case["sql"]: 100 + n for n, case in enumerate(module.CASES)}

    def answer(sql):
        text = _norm(sql)
        if text.startswith(SETTINGS):
            return (["status"], [("Statement executed successfully.",)])
        if text.startswith("SELECT CURRENT_ROLE"):
            return (["R", "W"], [("LEARN_READER", "LEARN_WH")])
        if text.startswith("SHOW PARAMETERS"):
            return (["key", "value"], [("STATEMENT_TIMEOUT_IN_SECONDS", "30")])
        return (["V"], [(values[sql],)])

    return fake_conn(answer)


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


def test_case_ids_are_unique_and_one_case_joins_two_tables():
    ids = [case["id"] for case in module.CASES]
    joins = [
        case["id"] for case in module.CASES
        if re.search(r"\bJOIN\b", case["sql"].upper()) and len(set(re.findall(r"RAW_[A-Z_]+", case["sql"].upper()))) >= 2
    ]
    print(f"OUTPUT: ids {ids!r}, join cases {joins!r}", flush=True)
    assert len(ids) == len(set(ids)), "Every id must be unique."
    assert joins, "At least one case must JOIN two RAW tables, such as RAW_ORDERS and RAW_PAYMENTS."


def test_evaluate_builds_the_cases_and_runs_the_agent_on_every_question(fake_conn, monkeypatch):
    calls = []

    def stub(client, conn, question):
        calls.append((client, conn, question))
        value = 100 + [c["question"] for c in module.CASES].index(question)
        return {"answer": f"It is {value}.", "sql": [], "turns": 1, "stop": "end_turn", "tokens": 0}

    monkeypatch.setattr(module, "answer", stub)
    client, conn = object(), _conn(fake_conn)
    report = _evaluate(client, conn)
    print(f"OUTPUT: {report['passed']}/{report['total']} passed, questions {[q for _, _, q in calls]!r}", flush=True)
    assert calls, "Pass agent=... to run_evals: a function that calls answer()."
    assert [q for _, _, q in calls] == [c["question"] for c in module.CASES], "Ask every question, unchanged, in the order of CASES."
    assert all(c is client and n is conn for c, n, _ in calls), "Pass client and conn through to answer()."
    assert (report["passed"], report["total"], report["pass_rate"]) == (len(module.CASES), len(module.CASES), 1.0)
    assert [r["id"] for r in report["results"]] == [c["id"] for c in module.CASES]
    assert [r["expected"] for r in report["results"]] == [100 + n for n in range(len(module.CASES))], "expected comes from running each case's sql."
    assert set(report["results"][0]) >= {"id", "question", "expected", "answer", "passed", "reason"}


def test_evaluate_prepares_the_session_before_the_ground_truth_sql(fake_conn, monkeypatch):
    monkeypatch.setattr(module, "answer", lambda client, conn, question: {"answer": "0"})
    conn = _conn(fake_conn)
    _evaluate(None, conn)
    executed = [_norm(s) for s in conn.executed]
    first_case = next(i for i, s in enumerate(executed) if s == _norm(module.CASES[0]["sql"]))
    print(f"OUTPUT: first statements {executed[:3]!r}", flush=True)
    assert "USE ROLE LEARN_READER" in executed[:first_case] and "USE SECONDARY ROLES NONE" in executed[:first_case], (
        "Run prepare(conn) first: the ground-truth SQL runs as LEARN_READER, like the agent's."
    )


def test_a_wrong_answer_fails_and_an_agent_error_is_a_failed_case(fake_conn, monkeypatch):
    def stub(client, conn, question):
        if question == module.CASES[0]["question"]:
            raise RuntimeError("API timed out")
        return {"answer": "I have no idea.", "sql": [], "turns": 1, "stop": "end_turn", "tokens": 0}

    monkeypatch.setattr(module, "answer", stub)
    report = _evaluate(None, _conn(fake_conn))
    print(f"OUTPUT: {report['passed']}/{report['total']} passed, first {report['results'][0]!r}", flush=True)
    assert report["passed"] == 0 and report["total"] == len(module.CASES), "A failed or wrong case still counts in the total."
    assert report["results"][0]["reason"] == "error: RuntimeError: API timed out"
