# AI agents course, phase 5, implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

> This is the AI agents half of the original phase 5 plan. The Snowflake half (Stages 11 to 14) lives in the `learn_snowflake` repo. Stages 7 and 8 here rely on the objects `uv run ai-agents-learn setup` creates in `LEARN_SNOWFLAKE.RAW`.

**Goal:** Finish the course: AI agents Stages 6 to 8 (Cortex Agents, evals, capstone), with the checker rule they need and drawings.

**Architecture:** Same engine as phases 1 to 4. The agent checker gains an `at_least` live expectation. AI agents Stage 6 is lessons only (spec decision 13).

**Tech Stack:** phase 4 stack. No new Python dependencies.

**Spec:** `docs/superpowers/specs/2026-12-05-snowflake-and-ai-agents-courses-design.md`.

## Global Constraints

- Everything in the phase 1 to 4 plans' Global Constraints still holds: no Unicode category `So` characters; no co-author trailer; draw-like-me drawings; Markdown lessons built to HTML; `exercises/` and `originals/` byte-identical; three hint levels with hint 3 a complete solution that passes the check on its own; one quiz file per stage with correct answers spread across letters.
- `LEARN_SNOWFLAKE.RAW` is never changed (100 / 99 / 113 rows; `credit_card` totals 87100). Phase 5 adds no users or roles and no grants to `LEARN_READER`.
- AI agents Stages 7 and 8 ask questions about `LEARN_SNOWFLAKE.RAW` only and run SQL through the Stage 4 `check_sql` guard as `LEARN_READER` with secondary roles `NONE` (ready-made `prepare(conn)` inside each scaffold). Default model `claude-haiku-5-5`, `max_tokens` 1024 per call.
- Lessons-only stages (AI agents 6) have lessons and a quiz, no exercises and no checks. Their lessons say the feature needs a card on a trial where the docs say so, and show the SQL or API calls as read-only examples.
- Facts about Snowflake features are checked against docs.snowflake.com, and Anthropic API facts against docs.anthropic.com; URLs go in each task report. Where the docs contradict this plan, follow the docs and report it.

## Review Focus

- An eval case whose agent run raises (API error, guard block bubbling up): `run_evals` records that case as failed with the error as its reason and goes on to the next case; the totals still count it. Test: `test_run_evals_records_error_and_continues` in `tests/stage7/test_run_evals.py` (Task 8).

---

### Task 6: Agent engine: at_least expectation

**Files:**
- Modify: `verifier/agent.py` (`_check_expectation` and its docstring)
- Test: `tests/engine/test_agent_verifier.py`

**Interfaces:**
- Produces `at_least`: a mapping; the result must be a dict and each `result[key]` must be a number (`int`, `float` or `Decimal`, not `bool`) `>=` the value. Failure: `expected {key} >= {value}, got {actual!r}` for the first failing key; a missing key reads `<missing>`.
- [ ] **Step 1: Failing tests:** `test_at_least_passes_when_equal_or_more`, `test_at_least_fails_with_actual_value`, `test_at_least_rejects_bool_and_missing`, `test_at_least_needs_a_dict`.
- [ ] **Step 2:** `uv run pytest tests/engine/test_agent_verifier.py`. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** `uv run pytest`. Expected: PASS. Commit `"Add the at_least expectation to the agent checker"`.

### Task 7: AI agents Stage 6, Cortex Agents (lessons only)

**Files:**
- Create: `lessons/stage6/{cortex_agents,snowflake_intelligence}.md` and `.html`, `quiz/stage6.yaml`
- Modify: `curriculum.yaml`, quiz-count tests

Stage id `stage_6_cortex_agents`, title `Stage 6 — Cortex Agents`. Lesson items carry `quiz:`; each lesson says near the top that the feature needs a card on a trial. Lessons cover: what a Cortex Agent is (orchestration over Cortex Analyst and Cortex Search tools, `CREATE AGENT`, the agent run REST API), the same question answered by the hand-built Stage 3 to 5 agent and by a Cortex Agent (read-along code, no run), trade-offs (control, cost, governance, where the loop runs), Snowflake Intelligence as the chat front end for agents, and the card requirement. Check every API name and object in the docs.
- [ ] **Step 1:** Add items; `uv run pytest`. Expected: FAIL.
- [ ] **Step 2:** Write content. Build HTML.
- [ ] **Step 3:** `uv run pytest`. Expected: PASS. Commit `"Add AI agents Stage 6: Cortex Agents"`.

### Task 8: AI agents Stage 7, Evals

**Files:**
- Create: `lessons/stage7/{why_evals,grading_answers}.md` and `.html`, `exercises/stage7/{eval_set,grade,run_evals}.py` and `originals/`, `tests/stage7/test_{eval_set,grade,run_evals}.py`, `tests/engine/solutions/stage7/*.py`, hints, `quiz/stage7.yaml`
- Modify: `curriculum.yaml`, `tests/engine/test_fixed_tests.py`, quiz-count tests

**Interfaces:**
- Consumes: Task 6 `at_least`; the Stage 4 `check_sql`, `prepare` and `token_budget.run_agent` contracts (shipped ready-made inside each scaffold).
- Produces (copied ready-made into Stage 8 scaffolds): `build_cases(conn, cases) -> list[dict]`, `grade(answer, expected) -> dict`, `run_evals(client, conn, cases, agent) -> dict`, with the shapes below.

Stage id `stage_7_evals`, title `Stage 7 — Evals`. Self-contained scaffolds.

Exercise contracts (exact):
- `eval_set.py`: the learner writes `CASES: list[dict]`, at least 5 entries, each `{"id": str, "question": str, "sql": str}` about `LEARN_SNOWFLAKE.RAW`; ids unique; must include id `order_count` (`SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS`) and id `completed_orders`. The learner writes `build_cases(conn, cases=CASES) -> list[dict]`: runs each `sql` (after `check_sql`; a blocked one raises `ValueError` naming the case id), and returns the cases with `"expected"` set to the first column of the first row, converted with `_json_value`. Ready-made `summary(conn) -> dict` returns `{"cases": len(built), "order_count": <expected of order_count>}`. Live: `with: [snowflake]`, `call: exercises.stage7.eval_set:summary`, `expect: {equals: {order_count: 99}, at_least: {cases: 5}}`.
- `grade.py`: the learner writes `grade(answer: str, expected) -> dict` returning `{"passed": bool, "reason": str}`. Numbers: when `expected` is a number, pull every number out of `answer` (allow thousands separators `1,234`, decimals, a leading minus) and pass when any is within 1% of `expected` or within 0.01 absolute. Text: when `expected` is a string, pass when it appears in `answer` ignoring case. `None` expected or empty answer fails with a reason. Fixed only, no live check (no API, no Snowflake).
- `run_evals.py`: the learner writes `run_evals(client, conn, cases: list[dict], agent=run_agent) -> dict` returning `{"passed": int, "total": int, "pass_rate": float, "results": list[dict]}`; each result `{"id", "question", "expected", "answer", "passed", "reason"}`. Calls `agent(client, conn, case["question"])` and grades `result["answer"]` with the shipped `grade`; an agent exception makes that case fail with `reason` = `error: {type}: {message}` and the loop goes on; `pass_rate` = `passed / total` (0.0 for no cases). The scaffold ships `run_agent` (the Stage 4 token-budget agent with the guard and `prepare`), `grade`, three ready-made cases (`order_count`, `completed_orders`, `credit_card_total` in dollars) and `run_default(client, conn) -> dict` that builds the cases and calls `run_evals`. Live: `with: [client, snowflake]`, `call: exercises.stage7.run_evals:run_default`, `expect: {keys: [passed, total, results], at_least: {passed: 2}}`.
- Fixed tests: `eval_set` with `fake_conn` (shape, unique ids, the two required ids, blocked SQL raises naming the case, `expected` from the first cell); `grade` table of cases (`"There are 99 orders."` vs 99 passes, `"1,234.5"` vs 1234.5 passes, `"98"` vs 99 fails, `"completed"` vs `"Completed"` passes, `None` fails); `run_evals` with a stub agent (counts, `pass_rate`, `test_run_evals_records_error_and_continues`, the agent receives the question unchanged).
- Lessons: why evals (non-determinism, regression after a prompt change), ground truth from SQL instead of hand-written answers, grading choices (exact, numeric tolerance, LLM-as-judge as a lesson only), reading a failure, cost of a run (a cost note for `run_evals`: 3 agent runs on `claude-haiku-5-5`).
- [ ] **Step 1:** Add items and fixed-test cases (solutions pass, scaffolds fail). Run. Expected: FAIL.
- [ ] **Step 2:** Write content. Build HTML.
- [ ] **Step 3:** `uv run pytest`. Expected: PASS. Commit `"Add AI agents Stage 7: evals"`.

### Task 9: AI agents Stage 8, Capstone

**Files:**
- Create: `lessons/stage8/capstone_brief.md` and `.html`, `exercises/stage8/{analyst_agent,analyst_eval}.py` and `originals/`, `tests/stage8/test_{analyst_agent,analyst_eval}.py`, `tests/engine/solutions/stage8/*.py`, hints, `quiz/stage8.yaml`
- Modify: `curriculum.yaml`, `tests/engine/test_fixed_tests.py`, quiz-count tests

**Interfaces:**
- Consumes: Task 8 `build_cases`, `grade`, `run_evals` (ready-made copies in `analyst_eval.py`); Stage 4 `check_sql` and `prepare` (ready-made in `analyst_agent.py`).

Stage id `stage_8_capstone`, title `Stage 8 — Capstone`.

Exercise contracts (exact):
- `analyst_agent.py`: the learner writes `schema_context(conn) -> str`: one line per table in `LEARN_SNOWFLAKE.RAW` with its columns and types, read from `LEARN_SNOWFLAKE.INFORMATION_SCHEMA.COLUMNS`, ordered by table then ordinal position. The learner writes `answer(client, conn, question: str, max_turns: int = 8, max_total_tokens: int = 20000) -> dict` returning `{"answer": str, "sql": list[str], "turns": int, "stop": str, "tokens": int}`: calls `prepare(conn)` once; the system prompt includes `schema_context(conn)` and says amounts are in cents; tools `run_sql` and `describe_table`; every `run_sql` goes through `check_sql` (blocked SQL becomes a `tool_result` with `is_error: True`); `sql` lists every statement the agent ran, in order, including blocked ones; stop values `end_turn`, `max_turns`, `budget` as in Stage 3 and 4. `if __name__ == "__main__":` reads questions from stdin in a loop and prints each answer and its SQL (lesson shows it; not checked). Live: `with: [client, snowflake]`, `args: ["What is the total credit card payment amount in dollars?"]`, `call: exercises.stage8.analyst_agent:answer`, `expect: {contains: {answer: "871"}, equals: {stop: end_turn}}`.
- `analyst_eval.py`: the learner writes `CASES` (at least 5, all about `RAW`, at least one joining two tables) and `evaluate(client, conn) -> dict` that builds the cases and runs `run_evals` with `agent=` a wrapper around the learner's `analyst_agent.answer`, returning the `run_evals` dict. Live: `with: [client, snowflake]`, `call: exercises.stage8.analyst_eval:evaluate`, `expect: {at_least: {passed: 4, total: 5}}`.
- Fixed tests: `schema_context` with `fake_conn` rows (format, order); `answer` with `fake_client` and `fake_conn` (`prepare` once, schema in the system prompt, `sql` order includes a blocked statement, stop rules, token budget); `analyst_eval` shape of `CASES` (count, unique ids, one join) and `evaluate` with a stub agent passed through.
- Lesson: the brief (a data analyst agent end to end: context, tools, guardrails, evals), what each earlier stage contributes, how to extend it (MCP server from Stage 5, Cortex Agent from Stage 6), cost of the two live checks.
- [ ] **Step 1:** Add items and fixed-test cases (solutions pass, scaffolds fail). Run. Expected: FAIL.
- [ ] **Step 2:** Write content. Build HTML.
- [ ] **Step 3:** `uv run pytest`. Expected: PASS. Commit `"Add AI agents Stage 8: capstone"`.

### Task 10: AI agents Stage 6 to 8 drawings and README

One drawing per lesson (5) plus `run_evals` (cases with SQL ground truth, the agent, the grader, the pass count) and `analyst_agent` (schema context, guard, read-only session, budget, tools inside the loop). README: stage rows for 6 to 8, which live checks touch Snowflake and the API, the cost of the Stage 7 and 8 live checks, the `RAW`-only scope and why, the Stage 4 prerequisite. Commit `"Add AI agents Stage 6-8 drawings"`.

### Task 12: Live smoke test (manual, for the user)

Phase 1 to 4 smoke tests (AI agents parts), plus: `uv run ai-agents-learn setup` on a fresh trial, run twice; AI agents Stages 7 and 8 with a real key. Record fixes in commits naming the exercise.
