"""Fixed test for exercises/stage7/grade.py. Plain Python: no network, no Snowflake,
no key."""

import importlib
import os

import pytest

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage7.grade"))


def _grade(answer, expected):
    try:
        result = module.grade(answer, expected)
    except NotImplementedError:
        pytest.fail("grade() still raises NotImplementedError. Replace the raise with your code.")
    print(f"OUTPUT: grade({answer!r}, {expected!r}) returned {result!r}", flush=True)
    assert isinstance(result, dict) and set(result) >= {"passed", "reason"}, 'Return {"passed": bool, "reason": str}.'
    assert isinstance(result["passed"], bool) and isinstance(result["reason"], str) and result["reason"], (
        "passed is a bool and reason is a non-empty string."
    )
    return result


@pytest.mark.parametrize("answer, expected, passed", [
    ("There are 99 orders.", 99, True),
    ("98", 99, False),
    ("The total is $1,234.5 in dollars.", 1234.5, True),
    ("1,234.5", 1234.5, True),
    ("1234.5", 1234.5, True),
    ("About 871 dollars.", 871.0, True),
    ("I found 87,100 rows and 871.00 dollars.", 871.0, True),
    ("There are 99.5 orders.", 99, True),
    ("There are 101 orders.", 99, False),
    ("There are 5 orders, and 99 of them shipped.", 99, True),
    ("4.03", 4, True),
    ("4.05", 4, False),
    ("0.005", 0, True),
    ("0.5", 0, False),
    ("The change was -5.", -5, True),
    ("The change was 5.", -5, False),
    ("order-99 shipped", 99, True),
    ("No numbers here.", 99, False),
])
def test_numbers(answer, expected, passed):
    assert _grade(answer, expected)["passed"] is passed


@pytest.mark.parametrize("answer, expected, passed", [
    ("completed", "Completed", True),
    ("67 orders are COMPLETED.", "completed", True),
    ("67 orders are shipped.", "completed", False),
])
def test_text(answer, expected, passed):
    assert _grade(answer, expected)["passed"] is passed


@pytest.mark.parametrize("answer, expected", [
    ("There are 99 orders.", None),
    ("", 99),
    ("   ", "completed"),
    (None, 99),
])
def test_nothing_to_grade_fails_with_a_reason(answer, expected):
    assert _grade(answer, expected)["passed"] is False


def test_the_reason_for_a_missed_number_lists_what_was_found():
    reason = _grade("I counted 98 orders and 12 customers.", 99)["reason"]
    assert "98" in reason and "12" in reason, "On a fail, the reason says which numbers were found."
