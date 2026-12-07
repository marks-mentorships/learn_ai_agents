"""Exercise: grade an answer.

NUMBER, a pattern that finds numbers in text, is ready-made below. You write grade().

TASK: write grade(answer: str, expected) -> dict, returning {"passed": bool, "reason": str}.
- expected is None: fail. There is nothing to compare with. The reason says so.
- answer is empty or only spaces: fail, with a reason that says so.
- expected is a number (int or float): NUMBER.findall(answer) gives every number in the
  answer as text, such as "99", "-5", "1,234.5". Remove the commas and make each a
  float. Pass when any of them is within 1% of expected, or within 0.01 of it. The
  1% is of abs(expected), so 87100 allows a difference of 871 and 4 allows 0.04, and
  0.01 is the least that is ever allowed. On a fail, the reason says which numbers were
  found. The answer "There are 99 orders." passes for 99, and "98" fails.
- expected is a string: pass when it appears in the answer, ignoring case.
  "completed" is in "67 orders are Completed".
Every reason is a short sentence a person can read in a report. Do not use Claude or
Snowflake here: grading is plain Python.

There is no live check: grade() never touches the API or Snowflake.

Lesson: lessons/stage7/grading_answers.html
"""

import re


NUMBER = re.compile(r"(?<!\w)-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?")


def grade(answer: str, expected) -> dict:
    # TODO: fail for a None expected or an empty answer; for a number, any number in the answer within 1% (or 0.01); for text, a case-insensitive match
    raise NotImplementedError("Write grade(): return {\"passed\": bool, \"reason\": str}.")
