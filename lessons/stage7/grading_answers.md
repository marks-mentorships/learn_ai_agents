# Grading answers

> **Before you start.** The Stage 7 live check for `run_evals` calls Claude and Snowflake, so it needs the same setup as Stage 4: `ANTHROPIC_API_KEY` in `.env` in the course folder, and the Snowflake objects from the Snowflake course or `uv run ai-agents-learn setup`. The `grade` exercise needs neither.

Your cases hold the true answer. The agent answers in a sentence. Something has to decide whether the sentence is right. That is the **grader**.

## Three ways to grade

**Exact match.** The answer equals the expected text, after you lower-case and trim it. Anthropic's eval guide shows this for classification, where the answer is one label ([Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests)). It is fast, free and strict. For your agent it is too strict: "There are 99 orders." and "99" and "I found 99 orders in RAW_ORDERS." are all right, and only one of them equals `99`.

**Check the fact.** Find what you are looking for in the answer and compare it. This is what `grade` does:

- **Text.** `expected` is a string such as `completed`: pass when it is in the answer, ignoring case.
- **Numbers.** `expected` is a number: pull every number out of the answer, and pass when any is close enough. The pattern in the scaffold accepts thousands separators (`1,234`), decimals and a leading minus. "Close enough" means within 1% of `expected`, or within 0.01, whichever is larger.

Why a tolerance? An agent that answers `871` for `871.0`, or `$870.99`, got the fact right. For a count, 1% is generous: 1% of 99 is 0.99, so 98 and 100 both fail, which is what you want. For a total of 87,100 it allows a difference of 871, which may be too loose for your data. The tolerance is a choice you make for each question, and a tolerance you widen to make a case pass means the eval stopped telling you something.

The weakness: `any` number. "I counted 5 orders in March and 99 in total" passes for 99, and so would "98 orders, and 99 is not right". A fact grader is fooled by an answer that contains the right number in the wrong sentence. With short one-sentence answers, which your system prompt asks for, that is rare, and when you run the file yourself it prints each answer, so you can see it when it happens.

**LLM-as-judge.** Ask a second model call to read the question, the expected answer and the agent's answer, and say pass or fail. This is for answers that have no single number or phrase: a summary, a tone, whether an explanation is correct. It needs a prompt like this one, shown here as an example only. This course does not run it:

```text
You grade an answer to a question about a database.
Question: {question}
Expected: {expected}
Answer: {answer}
Does the answer state the expected fact, with no wrong facts added?
Reply with exactly PASS or FAIL, then one sentence of reason.
```

A judge costs one more call per case. It can be wrong in its own way, so it is itself something to check on a few cases you know. Anthropic's guide adds that it is generally best to grade with a different model from the one that wrote the output. When a fact grader can do the job, as it can for counts and totals, use it: it is free, it gives the same result every time and it can be tested with a table of cases, like your fixed test.

![For the answer "I found 99 orders." and the expected value 99, exact match compares expected == answer and gives False because the wording differs: fast, free and too strict. Checking the fact, which is what grade does, finds the numbers in the answer, 99, sees it is within 1% of 99 and returns passed True with "found 99, expected 99"; 1% of 99 is 0.99, so 98 and 100 fail. An LLM judge is a second model call that reads the question, the expected value and the answer and replies PASS or FAIL with a reason, for summaries and tone, at one more call per case; it is shown here and not run. The fact grader is fooled if the right number sits in the wrong sentence.](../../images/stage7/grading_answers/three_graders.png)

## The shape of a grade

`grade(answer, expected)` returns a dict:

```python
{"passed": True,  "reason": "found 99, expected 99"}
{"passed": False, "reason": "no number within 1% of 99 in the answer (numbers found: 98)"}
```

The `reason` is for you, later, reading a failure. A bare `False` tells you nothing. Two inputs always fail, with a reason that says why: an `expected` of `None` (the case's query returned no row, so there is nothing to compare with) and an empty answer (the run stopped before the agent said anything, for example on `stop: "budget"`).

## The runner

`run_evals(client, conn, cases, agent=run_agent)` ties it together. For each case it calls `agent(client, conn, case["question"])` and grades the `answer` it gets back. Your Stage 4 token-budget agent is the default, with the guard, the budget and `prepare`. The `agent` argument is there so a test can pass in a stub that returns a fixed answer, and so you can later run the same cases on a different agent.

```python
{"passed": 2, "total": 3, "pass_rate": 0.667,
 "results": [{"id": "order_count", "question": "...", "expected": 99,
              "answer": "There are 99 orders.", "passed": True, "reason": "found 99, expected 99"},
             ...]}
```

![run_evals takes the cases, each with a question, its SQL and an expected value from build_cases (order_count 99, completed_orders 67, credit_card_total 871). Only the question goes to agent(client, conn, question), which is run_agent by default and is the only call inside the try. Its answer and the expected value go to grade(answer, expected), a number within 1%. If the agent call raises, the case gets answer "", passed False and the reason "error: RuntimeError: API timed out", counts in the total and the next case runs. The results come back in the order of the cases, for example order_count passed, completed_orders failed with that error and credit_card_total passed, ending with passed 2, total 3, pass_rate 0.667.](../../images/stage7/grading_answers/run_evals.png)

### When the agent raises

A real run can fail in the middle: the API times out, a rate limit hits, an agent that raises when the guard blocks a query lets that error come up through your code. If `run_evals` lets that exception out, you lose the results of the cases that already ran, and a flaky network looks like a broken agent. So an exception becomes a result:

```python
{"id": "status", ..., "answer": "", "passed": False, "reason": "error: RuntimeError: API timed out"}
```

and the loop goes on. The case still counts in `total`, since a case that did not pass is not a pass. Put only the call to the agent inside the `try`. A typo in your own grading code should crash the run so you see it, not become a failed case.

## Reading a failure

The live check shows only a pass or a fail and the count. To read each case, run the file yourself: `uv run python -m exercises.stage7.run_evals`. Its last lines are a block that runs `run_default` and prints, for every case, the id, PASS or FAIL, the `reason` and the `answer`. It calls Claude and Snowflake, so it costs what the live check costs.

A failed case has one of four causes. Read the `answer` and the `reason` before you change anything:

| What you see | Likely cause | What to change |
|---|---|---|
| The answer has a wrong number, and the agent's query, which you can find in Snowflake's query history by the tag `learn-agent`, used the wrong filter | The agent is wrong | The system prompt or the tool descriptions, then run all cases again |
| The answer looks right, and `expected` or the question has a different unit or meaning | The case is wrong | The case |
| The answer is right in words, and the grader says no, for example "ninety-nine" | The grader is too strict | `grade`, with a new row in its test table |
| A reason that starts with `error:` | The run broke, not the agent | The cause named in the reason: key, quota, network |

Do not widen the tolerance or delete the case to turn the report green. An eval that only ever passes tells you nothing.

### Noise

With 3 cases, one case changes the pass rate by 33 points. If the same agent scores 3 of 3 on Monday and 2 of 3 on Tuesday, you have not found a regression yet. Run the set again, and keep adding cases until a change of one case is a small change. The comparison that means something is the pass rate before and after your change, on the same cases, over several runs.

## What a run costs

Each case is a full agent run, so each case costs about what the `token_budget` check cost. At the README prices for `claude-haiku-5-5` ($0.10 per million input tokens, $0.50 per million output tokens), a run of 3 calls with 4,000 input tokens between them and 900 output tokens, thinking included, costs 4,000 x $0.10 / 1,000,000 = $0.0004 plus 900 x $0.50 / 1,000,000 = $0.00045: about $0.00085 per case.

The `run_default` live check asks 3 questions, so it costs about 3 x $0.00085 = $0.00255, under $0.003, or roughly 390 runs for one dollar. A set of 20 cases is about $0.017 per run. Every change you test with the full set costs that much again, which is why you run the set when you change something and not on every keystroke, and why the budget in `run_agent` still applies to each case. Each case also runs a few queries on `LEARN_WH`, which come from your trial credits. `grade` has no live check and costs nothing.

## Common pitfalls

- **Grading with exact match.** Correct answers fail on wording.
- **Letting an exception end the run.** One timeout throws away the other results.
- **Putting more than the agent call in the `try`.** A bug in your grader becomes a quiet failure.
- **Dividing by zero.** `pass_rate` is `0.0` when there are no cases.
- **Changing the question between the case and the agent.** Pass `case["question"]` as it is.
- **Fixing the report instead of the cause.** Read the answer first.

## Walkthrough

1. Open `exercises/stage7/grade.py`. `NUMBER` is ready-made. Write `grade`. Press `v`. The fixed check passes a table of answers and expected values. There is no live check.
2. Open `exercises/stage7/run_evals.py`. The agent, `grade`, `build_cases` and three cases are ready-made, and `run_default` builds the cases and runs them. Write `run_evals`. Press `v`. The live check runs `run_default` against your real Snowflake and Claude, and expects at least 2 of the 3 cases to pass. If it is 1 of 3, run `uv run python -m exercises.stage7.run_evals` and read the `reason` and the `answer` of each case: Claude may have worded an answer differently, and then you press `v` again.
