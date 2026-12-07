"""Fixed test for exercises/stage7/run_evals.py. Uses a stub agent, a fake client and a
fake connection: no network, no Snowflake, no key."""

import importlib
import inspect
import os
from decimal import Decimal

import pytest

from conftest import text_response

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage7.run_evals"))

RESULT_KEYS = {"id", "question", "expected", "answer", "passed", "reason"}
CASES = [
    {"id": "orders", "question": "How many orders?", "sql": "SELECT 1", "expected": 99},
    {"id": "status", "question": "Which status is the most common?", "sql": "SELECT 2", "expected": "completed"},
    {"id": "total", "question": "What is the total in dollars?", "sql": "SELECT 3", "expected": 871.0},
]


def _agent(answers):
    """A stub agent: answers[question] is the answer text, or an Exception to raise."""
    calls = []

    def agent(client, conn, question):
        calls.append((client, conn, question))
        answer = answers[question]
        if isinstance(answer, Exception):
            raise answer
        return {"answer": answer, "turns": 1, "stop": "end_turn", "tokens": 0}

    agent.calls = calls
    return agent


def _run(agent, cases=CASES, client="client", conn="conn"):
    try:
        return module.run_evals(client, conn, cases, agent=agent)
    except NotImplementedError:
        pytest.fail("run_evals() still raises NotImplementedError. Replace the raise with your code.")


def test_run_evals_counts_passes_and_the_rate():
    agent = _agent({
        "How many orders?": "There are 99 orders.",
        "Which status is the most common?": "shipped",
        "What is the total in dollars?": "$871.00",
    })
    report = _run(agent)
    print(f"OUTPUT: {report['passed']}/{report['total']} passed, rate {report['pass_rate']!r}", flush=True)
    assert (report["passed"], report["total"]) == (2, 3)
    assert report["pass_rate"] == pytest.approx(2 / 3), "pass_rate is passed / total."
    assert [r["id"] for r in report["results"]] == ["orders", "status", "total"], "Results are in the order of the cases."
    assert [r["passed"] for r in report["results"]] == [True, False, True]


def test_each_result_has_the_documented_keys():
    agent = _agent({
        "How many orders?": "There are 98 orders.",
        "Which status is the most common?": "completed",
        "What is the total in dollars?": "$871.00",
    })
    results = _run(agent)["results"]
    first = results[0]
    print(f"OUTPUT: first result {first!r}", flush=True)
    assert set(first) >= RESULT_KEYS, f"Each result has the keys {sorted(RESULT_KEYS)}."
    assert first["question"] == "How many orders?" and first["expected"] == 99
    assert first["answer"] == "There are 98 orders." and first["passed"] is False
    assert isinstance(first["reason"], str) and "98" in first["reason"], "reason is the reason grade() gave."


def test_a_perfect_run_and_an_empty_run():
    agent = _agent({
        "How many orders?": "99",
        "Which status is the most common?": "completed",
        "What is the total in dollars?": "871",
    })
    perfect = _run(agent)
    empty = _run(_agent({}), cases=[])
    print(f"OUTPUT: perfect {perfect['pass_rate']!r}, empty {empty!r}", flush=True)
    assert perfect["pass_rate"] == 1.0 and perfect["passed"] == perfect["total"] == 3
    assert empty == {"passed": 0, "total": 0, "pass_rate": 0.0, "results": []}, "No cases: pass_rate is 0.0, not a ZeroDivisionError."


def test_the_agent_receives_the_client_the_connection_and_the_question_unchanged():
    agent = _agent({c["question"]: "99 completed 871" for c in CASES})
    client, conn = object(), object()
    _run(agent, client=client, conn=conn)
    print(f"OUTPUT: agent saw questions {[q for _, _, q in agent.calls]!r}", flush=True)
    assert [q for _, _, q in agent.calls] == [c["question"] for c in CASES], "Pass case['question'] as it is."
    assert all(c is client and n is conn for c, n, _ in agent.calls), "Pass client and conn through to the agent."


def test_run_evals_records_error_and_continues():
    agent = _agent({
        "How many orders?": "There are 99 orders.",
        "Which status is the most common?": RuntimeError("API timed out"),
        "What is the total in dollars?": "$871.00",
    })
    report = _run(agent)
    failed = report["results"][1]
    print(f"OUTPUT: {report['passed']}/{report['total']} passed, failed case {failed!r}", flush=True)
    assert len(agent.calls) == 3, "An agent that raises must not stop the run: go on to the next case."
    assert (report["passed"], report["total"]) == (2, 3), "The failed case still counts in the total."
    assert report["pass_rate"] == pytest.approx(2 / 3)
    assert failed["passed"] is False and failed["answer"] == ""
    assert failed["reason"] == "error: RuntimeError: API timed out", 'reason is f"error: {type(e).__name__}: {e}".'
    assert set(failed) >= RESULT_KEYS and failed["id"] == "status"
    assert [r["passed"] for r in report["results"]] == [True, False, True]


def test_every_case_can_fail_with_an_error():
    agent = _agent({c["question"]: ValueError(f"bad {c['id']}") for c in CASES})
    report = _run(agent)
    print(f"OUTPUT: {report['passed']}/{report['total']} passed", flush=True)
    assert (report["passed"], report["total"], report["pass_rate"]) == (0, 3, 0.0)
    assert [r["reason"] for r in report["results"]] == ["error: ValueError: bad orders", "error: ValueError: bad status", "error: ValueError: bad total"]


def test_the_default_agent_is_run_agent():
    default = inspect.signature(module.run_evals).parameters["agent"].default
    assert default is module.run_agent, "The agent parameter defaults to run_agent."


def test_run_default_builds_the_cases_and_runs_the_agent(fake_client, fake_conn):
    values = {case["id"]: value for case, value in zip(module.CASES, (99, 67, 871.0))}
    by_sql = {case["sql"]: values[case["id"]] for case in module.CASES}

    def answer(sql):
        text = " ".join(sql.split()).upper()
        if text.startswith(("USE ", "ALTER SESSION")):
            return (["status"], [("Statement executed successfully.",)])
        if text.startswith("SELECT CURRENT_ROLE"):
            return (["R", "W"], [("LEARN_READER", "LEARN_WH")])
        if text.startswith("SHOW PARAMETERS"):
            return (["key", "value"], [("STATEMENT_TIMEOUT_IN_SECONDS", "30")])
        return (["V"], [(by_sql[sql],)])

    client = fake_client([text_response("99 orders."), text_response("Completed: 67."), text_response("It is $871.00.")])
    try:
        report = module.run_default(client, fake_conn(answer))
    except NotImplementedError:
        pytest.fail("run_default() needs run_evals(). Write it first.")
    print(f"OUTPUT: {report['passed']}/{report['total']} passed", flush=True)
    assert (report["passed"], report["total"]) == (3, 3)
    assert [call["messages"][0]["content"] for call in client.calls] == [case["question"] for case in module.CASES]


def test_a_decimal_ground_truth_stays_a_number_the_grader_can_compare(fake_conn):
    sql = "SELECT SUM(AMOUNT) / 100 FROM LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS WHERE PAYMENT_METHOD = 'credit_card'"
    conn = fake_conn({sql: (["S"], [(Decimal("871.00"),)])})
    built = module.build_cases(conn, [{"id": "total", "question": "q", "sql": sql}])
    expected = built[0]["expected"]
    verdict = module.grade("The total is $871.", expected)
    print(f"OUTPUT: expected {expected!r}, grade {verdict!r}", flush=True)
    assert expected == 871 and type(expected) is int, "A whole Decimal becomes an int, so expected is a number."
    assert verdict["passed"] is True
