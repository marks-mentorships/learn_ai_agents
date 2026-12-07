# Why evals

> **Before you start.** As in Stage 4, this needs `LEARN_SNOWFLAKE.RAW` and the role `LEARN_READER`. If you did the Snowflake course you already have them. Otherwise run `uv run ai-agents-learn setup` once from the course folder. The live check runs over `[learn]`, or over `[learn_svc]` if you set `SNOWFLAKE_CONNECTION=learn_svc` in `.env` in the course folder. This stage reuses the Stage 4 guard `check_sql` and the session `prepare`: they are ready-made in each exercise file.

You have an agent that answered "How many rows are in `RAW_ORDERS`?" correctly. How do you know it will do so tomorrow, or after you change its prompt? Running it once and reading the answer is a test of one case on one day. An **eval** is the same idea made repeatable: a fixed set of questions with known answers, a grader and a runner that gives you a score.

## Why one run is not enough

**The same question can come out differently.** Claude picks its words, and often its SQL, fresh on each run. Two runs of "How many orders are completed?" can use `STATUS = 'completed'` once and a `LIKE` filter the next time, or answer in a sentence once and in a list the next. Your Stage 4 live check says so itself: "If the answer has no 99 in it, Claude worded it differently; press `v` again." One pass proves little, and one fail may be luck.

**A change can fix one thing and break another.** You tighten the system prompt so the agent stops writing paragraphs. Now it answers in one short sentence, and it also stops calling `describe_table` before it writes SQL, so questions about a column it has not seen start to fail. You would not notice from the question you were testing. This is a **regression**: something that worked before no longer does. The only protection is to keep many questions and run all of them after every change.

So an eval set is to an agent what a test suite is to code, with one difference. A code test either passes or fails. An agent eval gives you a **pass rate**, such as 5 of 6, and you compare that number before and after a change. Anthropic's guide on building evals makes the same points: tie your success criteria to the task, include edge cases, and prefer more questions that can be graded automatically over a few graded by hand ([Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests)).

## The three parts

| Part | What it does | Where you build it |
|---|---|---|
| Cases | A question and the true answer | `eval_set.py` (this lesson) |
| Grader | Decides if an answer matches the true answer | `grade.py` (next lesson) |
| Runner | Asks the agent every question and grades each answer | `run_evals.py` (next lesson) |

![The question "How many orders are completed?" gives two runs: run 1 writes STATUS = 'completed' and answers "There are 67 completed orders.", run 2 writes STATUS LIKE 'compl%' and answers "- 67 completed orders". Both are right but worded differently, so one run proves little. An eval keeps many questions: the cases (eval_set.py, a question and its true answer from SQL) go to the runner (run_evals.py, which asks the agent every question and grades each), which uses the grader (grade.py, pass or fail with a reason), and the result is a pass rate such as 5 of 6, to compare before and after a change.](../../images/stage7/why_evals/one_run_not_enough.png)

## Ground truth from SQL

Where does the true answer come from? You could type it in: `{"question": "How many orders?", "expected": 99}`. That works until someone loads one more row. Then your eval says the agent is wrong when it is right, and you trust the eval less every time it cries wolf. A typo does the same thing from day one.

Your data already knows the answer. Write the query that gives it, and let Snowflake compute `expected`:

```python
CASES = [
    {"id": "order_count",
     "question": "How many orders are in LEARN_SNOWFLAKE.RAW.RAW_ORDERS?",
     "sql": "SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"},
    ...
]
```

`build_cases(conn, cases)` runs each `sql` and returns the same dicts with one more key:

```python
{"id": "order_count", "question": "...", "sql": "...", "expected": 99}
```

The rules for the SQL are the ones from Stage 4:

- **The SQL goes through `check_sql`.** Your case list is code that runs queries on your account. A case with a `DELETE` in it is a bug, so `build_cases` raises a `ValueError` that names the case, and nothing runs. The session is also set up by `prepare(conn)` for `LEARN_READER` with secondary roles `NONE`, so the role says no even if the guard misses something.
- **The agent never sees `sql` or `expected`.** Only the `question` goes to it. If the agent could see the answer, you would be testing whether it can copy.
- **One value per case.** `expected` is the first column of the first row. A question with a list as an answer needs a different grader, so start with counts and totals.

### Numbers that come back as `Decimal`

The ready-made `_json_value` from Stage 2 turns any value that is not `None`, text, a number or a bool into text with `str()`. Snowflake returns `COUNT(*)` as a Python `int`, so that is fine. But `SUM(AMOUNT) / 100` is a `NUMBER` with decimals, which comes back as a `Decimal`, and `str(Decimal("871.00"))` is the text `"871.00"`. Then `expected` is a string, and the grader would look for the letters `871.00` in the answer instead of comparing numbers. If the agent says "$871" it fails.

So `build_cases` converts a `Decimal` before it calls `_json_value`: an `int` when the value is whole (`Decimal("871.00")` becomes `871`), a `float` otherwise (`Decimal("87.10")` becomes `87.1`). The ground truth stays a number whatever the SQL returns.

You can also cast in the SQL, which keeps the result a plain number from the start. It is a tip, not a requirement:

```sql
SELECT SUM(AMOUNT)::FLOAT / 100 FROM LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS WHERE PAYMENT_METHOD = 'credit_card'
```

The `amount` column in this course is in cents, so `/ 100` gives dollars, and the question says "in dollars" so the agent and the case agree on the unit. A case whose question and SQL use different units fails a correct agent every time.

### Picking good cases

- **Include more than counts.** A filter (`STATUS = 'completed'`), a total across a join and a different table each fail in different ways.
- **Name the table in the question.** `LEARN_SNOWFLAKE.RAW.RAW_ORDERS` in the question keeps the agent from guessing. Real users do not do this, so later you can add a harder version of the same case.
- **Watch for words with two meanings.** "Returned" could mean `returned` only or also `return_pending`. If the question is ambiguous, an agent that picks the other meaning is not wrong, your case is.
- **Start with 5 to 10.** Add a case each time you find a failure that your set did not catch.

## What the check costs

`eval_set` does not call Claude, so it costs nothing on your Anthropic account. The live check opens one Snowflake connection, runs `prepare` and one `COUNT(*)` or `SUM` per case, a few seconds of `LEARN_WH` from your trial credits.

## Common pitfalls

- **Typing the expected answer.** It goes stale and hides real regressions behind false alarms.
- **Skipping `check_sql`.** Case SQL is still SQL that runs on your account.
- **Leaving a `Decimal` as text.** Convert it to a number before `_json_value`, or the case turns into a string match.
- **Mixing units.** Cents in the SQL, dollars in the question.
- **Duplicate ids.** The report names cases by `id`.

## Walkthrough

1. Open `exercises/stage7/eval_set.py`. `check_sql`, `prepare`, `_json_value` and `summary` are ready-made. Write at least 5 cases in `CASES`, including `order_count` and `completed_orders`, then write `build_cases`. Press `v`.
2. The live check calls `summary(conn)`, which runs `prepare` and your `build_cases`, and expects `order_count` to be 99 and at least 5 cases. If it is not 99, run your SQL in a worksheet and check the table name.
