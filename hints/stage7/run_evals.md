## Hint 1

`grade` and `build_cases` are ready-made, so `run_evals` is one loop plus the totals:

1. For each case, call `agent(client, conn, case["question"])`. The answer is `result["answer"]`.
2. Grade it with `grade(answer, case["expected"])`. That gives `passed` and `reason`.
3. Collect one result dict per case, then count how many passed.

The part that matters: the call to `agent` can raise. Catch the exception for that case only, and keep going.

## Hint 2

Put only the agent call in the `try`, so a bug in your own code is not hidden as a failed case:

```python
try:
    text = agent(client, conn, case["question"])["answer"]
except Exception as e:
    text, verdict = "", {"passed": False, "reason": f"error: {type(e).__name__}: {e}"}
else:
    verdict = grade(text, case["expected"])
```

A failed case is still a result, so `total` counts it. `pass_rate` is `passed / total`, and `0.0` when `total` is 0.

## Hint 3

```python
def run_evals(client, conn, cases: list[dict], agent=run_agent) -> dict:
    results = []
    for case in cases:
        try:
            text = agent(client, conn, case["question"])["answer"]
        except Exception as e:
            text, verdict = "", {"passed": False, "reason": f"error: {type(e).__name__}: {e}"}
        else:
            verdict = grade(text, case["expected"])
        results.append({
            "id": case["id"], "question": case["question"], "expected": case["expected"],
            "answer": text, "passed": verdict["passed"], "reason": verdict["reason"],
        })
    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    return {"passed": passed, "total": total, "pass_rate": passed / total if total else 0.0, "results": results}
```

The live check asks the real agent 3 questions and expects at least 2 passed. If a case fails, run `uv run python -m exercises.stage7.run_evals` and read its `reason` and answer: a different wording or a different number is information, not necessarily a bug in your code.
