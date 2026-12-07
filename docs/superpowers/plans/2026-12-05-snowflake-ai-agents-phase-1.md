# Snowflake and AI Agents courses, phase 1, implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remove the `dbt-snowflake` demo course and turn `snowflake/` and `ai-agents/` into full courses with working checkers, Stages 0 and 1, drawings and site registration.

**Architecture:** Each course copies the dbt course engine (`cli/`, `quiz/`, `verifier/base.py`, `verifier/file.py`, `verifier/local.py`) with icons stripped, and adds one checker class: `SnowflakeVerifier` (connects to the learner's trial account and runs rules from `snowflake_checks`) and `AgentVerifier` (runs a fixed pytest file against a fake client, then live calls from `agent_checks`). Lessons are Markdown built to HTML by a copy of `terminal/build_lessons.py`; drawings are rendered by a copy of `dbt/drawings/render.mjs`.

**Tech Stack:** Python 3.11+, uv, Typer, Rich, PyYAML, pytest, `snowflake-connector-python>=3.12`, `anthropic`, `python-dotenv`, Node + Playwright + roughjs for drawings.

**Spec:** `docs/superpowers/specs/2026-12-05-snowflake-and-ai-agents-courses-design.md` (plus `GLOSSARY.md`, `docs/adr/0001`, `docs/adr/0002`).

## Global Constraints

- No icons or emoji in any code, CLI output or curriculum: no character with Unicode category `So`. Replace dbt's icons with plain words (`PASS`, `FAIL`, `Lesson`, `Exercise`, `Hint`, `Done`).
- Never add a co-author trailer to commits.
- `assets/ask.js`, `netlify/functions/ask.mjs`, `netlify/ask.test.mjs`, `assets/ask.css`, `.gitignore` have uncommitted user edits. Change only the lines named in a task; stage with `git add -p`.
- Snowflake connection name comes from `SNOWFLAKE_CONNECTION`, default `learn`. Course objects: database `LEARN_SNOWFLAKE`, schema `WORK`, warehouse `LEARN_WH` (XSMALL, `AUTO_SUSPEND = 60`), role `LEARN_ROLE`, resource monitor `LEARN_MONITOR` (`CREDIT_QUOTA = 10`), workspace `LEARN_SNOWFLAKE.WORK.COURSE_WS`.
- Live agent model comes from `AGENT_MODEL`, default `claude-haiku-5-5`. Key from `ANTHROPIC_API_KEY`, loaded from `ai-agents/.env`.
- Engine tests live in `<course>/tests/engine/` and are the only default pytest path (`testpaths = ["tests/engine"]`). Learner-facing fixed tests live in `ai-agents/tests/stageN/`.
- Drawings follow the draw-like-me rules: ink `#111`, violet `#7c3aed` highlight at 0.28 opacity (at most two), one blue `#2f6fdb` accent, Architects Daughter, text at least 34px, signature on every image, real values. Header: `// size:`, `// out: images/stageN/<item_id>/<name>.png`, `// Reader gets:`.
- Lesson pages: Markdown in `lessons/stageN/<id>.md`, built HTML committed beside it, alt text is a full sentence.

## Review Focus

- Snowflake unreachable or `connections.toml` missing: the checker must return one failed test named `connect to Snowflake` with a message naming `~/.snowflake/connections.toml` and `[learn]`, not a traceback. Test: `test_connect_failure_is_one_clear_test`.
- An exercise `.sql` file with a `PUT file://...` relative path: the checker must run it from the course root. Test: `test_run_file_runs_from_course_root`.
- `SHOW` values differ in case and format (`X-Small`, `10.00`, `true`): `object_property` compares case-insensitively on `str(value).strip()`. Test: `test_object_property_is_case_insensitive`.
- `ANTHROPIC_API_KEY` missing: the live part fails with one test named `live call` telling the learner to add the key to `.env`; the fixed part still runs. Test: `test_live_without_key_fails_clearly`.
- A learner exercise that raises `NotImplementedError` (the scaffold): fixed tests must fail with the scaffold's message, not error out of the checker. Test: `test_scaffold_fails_fixed_check`.

---

### Task 1: Remove the dbt-snowflake demo course

**Files:**
- Delete: `dbt-snowflake/`
- Modify: `build.py:25` (drop the tuple), `assets/ask.js:3`, `netlify/functions/ask.mjs:8`, `netlify.toml:7`, `course.md` (section 5 and line 5), `../COURSES.md` (`learn_dbt_snowflake` section and summary line)
- Regenerated: `curriculum.yaml`, `index.html`

- [ ] **Step 1:** `git rm -r dbt-snowflake`
- [ ] **Step 2:** Remove `dbt-snowflake` from the course list in `assets/ask.js`, the `LESSON` regex in `netlify/functions/ask.mjs`, and `included_files` in `netlify.toml`. Drop the `build.py` tuple. Delete section 5 of `course.md` and renumber; drop `dbt + Snowflake` from line 5. Remove the `learn_dbt_snowflake` section and summary line from `../COURSES.md`.
- [ ] **Step 3:** Run `uv run build.py`. Expected: `curriculum.yaml + index.html: 5 courses, ...`.
- [ ] **Step 4:** Run `node --test netlify/ask.test.mjs`. Expected: all pass.
- [ ] **Step 5:** Run `rg -n "dbt-snowflake|dbt \+ Snowflake" -g '!dbt/**' -g '!docs/**' -g '!.netlify/**'`. Expected: no matches.
- [ ] **Step 6:** Commit only the named hunks: `git add -p assets/ask.js netlify/functions/ask.mjs` then `git add build.py netlify.toml course.md curriculum.yaml index.html` and `git commit -m "Remove the dbt + Snowflake demo course"`. Commit `../COURSES.md` separately in its own repo if it is one.

### Task 2: Snowflake course engine skeleton

**Files:**
- Create: `snowflake/pyproject.toml`, `snowflake/.gitignore`, `snowflake/cli/{__init__,main,curriculum,state}.py`, `snowflake/quiz/{__init__,loader,runner}.py`, `snowflake/verifier/{__init__,base,file,local}.py`, `snowflake/build_lessons.py`, `snowflake/tests/engine/test_no_icons.py`
- Modify: `snowflake/curriculum.yaml` (keep existing lessons for now)

**Interfaces:**
- Produces: `cli.main:app` exposed as `snowflake-learn`; `VERIFIER_REGISTRY` in `cli/main.py`; `COURSE_NAME = "snowflake-learn"`; `verifier.base.{TestResult, VerifyResult, BaseVerifier}` unchanged from dbt.

- [ ] **Step 1: Write the failing test** `tests/engine/test_no_icons.py`:

```python
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def test_no_icons_in_engine_or_curriculum():
    files = [*ROOT.glob("cli/*.py"), *ROOT.glob("quiz/*.py"), *ROOT.glob("verifier/*.py"), ROOT / "curriculum.yaml"]
    bad = [(f.name, ch) for f in files for ch in f.read_text() if unicodedata.category(ch) == "So"]
    assert not bad, f"icons found: {bad[:10]}"
```

- [ ] **Step 2:** Copy dbt's engine files (above), `terminal/build_lessons.py`, and run `cd snowflake && uv run pytest`. Expected: FAIL listing dbt's icons.
- [ ] **Step 3:** Strip icons and `COURSE_EMOJI`; set `COURSE_NAME` default `snowflake-learn`; registry `{"local": LocalVerifier, "file": FileVerifier}` for now; remove dbt-specific reset paths. `pyproject.toml`: name `snowflake-learn`, script `snowflake-learn = "cli.main:app"`, deps typer, rich, pyyaml, pytest, markdown, `snowflake-connector-python>=3.12`; `testpaths = ["tests/engine"]`. `.gitignore`: `.venv/`, `__pycache__/`, `progress.txt`, `drawings/node_modules/`.
- [ ] **Step 4:** Run `uv run pytest` (PASS) and `uv run snowflake-learn list` (lists the 6 existing lessons, no icons).
- [ ] **Step 5:** Commit `"Add the course engine to the Snowflake course"`.

### Task 3: Snowflake checker

**Files:**
- Create: `snowflake/verifier/snowflake.py`, `snowflake/tests/engine/test_snowflake_verifier.py`, `snowflake/tests/engine/fakes.py`
- Modify: `snowflake/cli/main.py` (register `"snowflake": SnowflakeVerifier`)

**Interfaces:**
- Produces:
  - `connect() -> snowflake.connector.SnowflakeConnection` using `connection_name=os.environ.get("SNOWFLAKE_CONNECTION", "learn")`.
  - `@dataclass CheckContext: conn; root: Path; last_columns: list[str]; last_rows: list[tuple]`
  - `RuleHandler = Callable[[CheckContext, dict], list[TestResult]]`; `RULE_HANDLERS: dict[str, RuleHandler]` with keys `connection_ok`, `run_file`, `object_exists`, `object_property`, `query_value`, `last_result`, `workspace_file_exists`.
  - `class SnowflakeVerifier(BaseVerifier)` with `verify(exercise_path) -> VerifyResult` and a constructor arg `connect_fn=connect` so tests inject a fake.
  - `drop_course_objects(conn) -> None` running `DROP DATABASE IF EXISTS LEARN_SNOWFLAKE; DROP WAREHOUSE IF EXISTS LEARN_WH; DROP WAREHOUSE IF EXISTS LEARN_WH_LOAD;`.
- Rule fields:
  - `run_file`: `path` (default the item's `exercise`). Runs `conn.execute_string(text, remove_comments=True)` with cwd set to the course root; stores the last cursor's columns and rows in the context.
  - `object_exists`: `show` (plural, e.g. `WAREHOUSES`, `RESOURCE MONITORS`, `WORKSPACES`), `name`, optional `in`. SQL: `SHOW {show} LIKE '{name}' [IN {in}]`.
  - `object_property`: the same plus `column`, `expected`.
  - `query_value`: `sql` (may be several statements), `expected`; compares the first column of the first row of the last statement.
  - `last_result`: `columns` (all must be present, case-insensitive), `min_rows`.
  - `workspace_file_exists`: `workspace`, `path`; runs `LIST 'snow://workspace/{workspace}/versions/head/'` and matches a row whose name ends with `path`.

- [ ] **Step 1: Write failing tests** in `test_snowflake_verifier.py`, using `fakes.FakeConnection(responses: dict[str, tuple[list[str], list[tuple]]])`, which matches SQL by substring and records executed statements:
  - `test_connect_failure_is_one_clear_test`: `connect_fn` raises; result has exactly one test named `connect to Snowflake`, failed, message contains `~/.snowflake/connections.toml` and `[learn]`.
  - `test_run_file_runs_from_course_root`: inside the handler, `os.getcwd()` equals the course root.
  - `test_object_exists_passes_and_fails`: `SHOW WAREHOUSES LIKE 'LEARN_WH'` with one row passes; with zero rows fails with message `LEARN_WH not found`.
  - `test_object_property_is_case_insensitive`: `size` `X-Small` matches expected `x-small`; `auto_suspend` `60` matches `60`.
  - `test_query_value_uses_last_statement`.
  - `test_last_result_checks_columns_and_rows`.
  - `test_workspace_file_exists`.
  - `test_unknown_rule_fails`.
  - `test_missing_checks_reports_syntax_error`: item without `snowflake_checks` gives `syntax_error` naming `snowflake_checks`.
- [ ] **Step 2:** Run `uv run pytest tests/engine/test_snowflake_verifier.py -v`. Expected: FAIL (module missing).
- [ ] **Step 3:** Implement `verifier/snowflake.py` against the interfaces above, modeled on `dbt/verifier/dbt.py` (`_find_snowflake_checks` mirrors `_find_dbt_checks`). Use `contextlib.chdir(root)` for `run_file`.
- [ ] **Step 4:** Run the tests. Expected: PASS.
- [ ] **Step 5:** Commit `"Add the Snowflake checker"`.

### Task 4: Snowflake reset and catch-up

**Files:**
- Modify: `snowflake/cli/main.py` (`reset`, new `catch-up` command)
- Create: `snowflake/setup/catch_up/stage0.sql`, `snowflake/setup/catch_up/stage1.sql`, `snowflake/tests/engine/test_reset_and_catch_up.py`

**Interfaces:**
- Consumes: `connect`, `drop_course_objects` from Task 3.
- Produces: `snowflake-learn reset` restores originals, resets progress and calls `drop_course_objects`; `snowflake-learn catch-up STAGE` runs `setup/catch_up/stage{STAGE}.sql` through `conn.execute_string`. Each catch-up file is cumulative (stage 1 includes stage 0).

- [ ] **Step 1: Write failing tests:** `test_reset_drops_course_objects` (fake connection records the three `DROP` statements); `test_catch_up_runs_stage_file`; `test_every_stage_with_exercises_has_catch_up` (reads `curriculum.yaml`).
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement. Catch-up SQL content comes from the Stage 0 and Stage 1 hint 3 solutions written in Tasks 5 and 6; write them in those tasks and keep this task's files as the final cumulative copies.
- [ ] **Step 4:** Run. Expected: PASS. Commit `"Add reset and catch-up to the Snowflake course"`.

### Task 5: Snowflake Stage 0, Orientation

**Files:**
- Create under `snowflake/`: `lessons/stage0/{what_is_snowflake,architecture,sign_up,workspaces}.md` and built `.html` (move the demo's `what_is_snowflake.html` and `architecture.html` content into Markdown); `exercises/stage0/{connect,course_setup,course_workspace,hello}.sql` and identical `originals/`; `hints/stage0/{connect,course_setup,course_workspace}.md`; `quiz/stage0.yaml`; `tests/engine/test_curriculum_files.py`
- Modify: `snowflake/curriculum.yaml`

**Interfaces:**
- Consumes: rule types from Task 3.

Items and checks (exact):

| id | type | checks |
|---|---|---|
| `what_is_snowflake` | lesson | |
| `architecture` | lesson | |
| `sign_up` | lesson | Enterprise edition, AWS, 30 days or $400, card before Stage 13, catch-up |
| `connect` | exercise | `connection_ok`; `run_file`; `last_result` columns `[CURRENT_USER, CURRENT_ROLE, CURRENT_WAREHOUSE]` (the scaffold asks for these aliases), `min_rows: 1` |
| `course_setup` | exercise | `run_file`; `object_property` `WAREHOUSES` `LEARN_WH` `size` = `X-Small`; same `auto_suspend` = `60`; same `resource_monitor` = `LEARN_MONITOR`; `object_exists` `DATABASES` `LEARN_SNOWFLAKE`; `object_exists` `SCHEMAS` `WORK` in `DATABASE LEARN_SNOWFLAKE`; `object_exists` `ROLES` `LEARN_ROLE`; `object_property` `RESOURCE MONITORS` `LEARN_MONITOR` `credit_quota` = `10.00` |
| `workspaces` | lesson | Workspaces editor, private, shared and Git workspaces, `snow://workspace/` paths |
| `course_workspace` | exercise | `run_file` (creates `COURSE_WS` and `PUT`s `exercises/stage0/hello.sql`); `object_exists` `WORKSPACES` `COURSE_WS` in `SCHEMA LEARN_SNOWFLAKE.WORK`; `workspace_file_exists` `LEARN_SNOWFLAKE.WORK.COURSE_WS` `hello.sql` |

- [ ] **Step 1: Write the failing test** `test_curriculum_files.py`: every path key in `curriculum.yaml` exists; every exercise has `verifier: snowflake` and a `snowflake_checks.rules` list whose types are all in `RULE_HANDLERS`; every `exercises/` file is byte-identical to its `originals/` file; every lesson `.html` contains `<title>` and `assets/ask.js`.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Write the content. Scaffolds are SQL comment blocks stating the task, with `-- TODO` where statements go. Hints follow `## Hint 1..3`, hint 3 is the full solution. `quiz/stage0.yaml` has 4 questions with `related_item` set. Run `uv run python build_lessons.py`.
- [ ] **Step 4:** Run `uv run pytest`. Expected: PASS. Run `uv run snowflake-learn list`. Expected: Stage 0 shows 4 lessons and 3 exercises.
- [ ] **Step 5:** Commit `"Add Snowflake Stage 0: orientation, course setup and the course workspace"`.

### Task 6: Snowflake Stage 1, Compute and cost

**Files:**
- Create under `snowflake/`: `lessons/stage1/{warehouses_credits,multi_cluster,query_history}.md` and `.html` (move the demo's `warehouses_credits.html` content); `exercises/stage1/{warehouse_sizing,multi_cluster_wh,cost_guardrails,query_history_top}.sql` and `originals/`; `hints/stage1/*.md`; `quiz/stage1.yaml`
- Delete: the demo's `lessons/stage1/{roles_rbac,loading_data,time_travel_clone}.html` (their topics return in Stages 2, 3 and 5)
- Modify: `snowflake/curriculum.yaml`

| id | type | checks |
|---|---|---|
| `warehouses_credits` | lesson | |
| `warehouse_sizing` | exercise | `run_file`; `object_property` `WAREHOUSES` `LEARN_WH_LOAD`: `size` = `Small`, `auto_suspend` = `60`, `auto_resume` = `true` |
| `multi_cluster` | lesson | |
| `multi_cluster_wh` | exercise | `run_file`; `object_property` `LEARN_WH_LOAD`: `min_cluster_count` = `1`, `max_cluster_count` = `3`, `scaling_policy` = `ECONOMY` |
| `cost_guardrails` | exercise | `run_file`; `object_property` `LEARN_WH_LOAD` `resource_monitor` = `LEARN_MONITOR`; `query_value` `SHOW PARAMETERS LIKE 'STATEMENT_TIMEOUT_IN_SECONDS' IN WAREHOUSE LEARN_WH_LOAD; SELECT "value" FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()))` = `600` |
| `query_history` | lesson | |
| `query_history_top` | exercise | `run_file`; `last_result` columns `[QUERY_ID, WAREHOUSE_NAME, TOTAL_ELAPSED_TIME]`, `min_rows: 1` |

- [ ] **Step 1:** Add the items to `curriculum.yaml`; run `uv run pytest`. Expected: FAIL (files missing).
- [ ] **Step 2:** Write content as in Task 5; update `setup/catch_up/stage1.sql`.
- [ ] **Step 3:** Run `uv run pytest`. Expected: PASS. Commit `"Add Snowflake Stage 1: compute and cost"`.

### Task 7: Snowflake drawings and README

**Files:**
- Create: `snowflake/drawings/{render.mjs,package.json,README.md}` (copied from dbt), `snowflake/drawings/src/stage0/*.js`, `snowflake/drawings/src/stage1/*.js`, `snowflake/images/stage{0,1}/<item_id>/*.png`, `snowflake/images/fonts/architects-daughter.woff2`
- Modify: `snowflake/README.md` (dbt README section order: one-liner, before you start, prerequisites, setup, running, interactive session, CLI commands, how exercises work), lesson `.md` files to embed images, then rebuild HTML

One drawing per lesson, plus `course_setup` and `course_workspace`. Each states its `// Reader gets:` sentence first; the data must be true (warehouse sizes 1, 2, 4, 8 credits per hour; trial 30 days or $400).

- [ ] **Step 1:** `cd snowflake/drawings && npm install && npx playwright install chromium-headless-shell && node render.mjs`. Expected: one PNG per `// out:` line.
- [ ] **Step 2:** Open every PNG with the Read tool; fix cut-off text, overlaps, highlight above ink; re-render until clean.
- [ ] **Step 3:** README covers: Enterprise trial on AWS, `connections.toml` with a `[learn]` block, `uv sync`, `uv run snowflake-learn`, key table without icons, `catch-up`, cost note.
- [ ] **Step 4:** `uv run python build_lessons.py && uv run pytest`. Expected: PASS. Commit `"Add Snowflake Stage 0-1 drawings and the course README"`.

### Task 8: AI agents course engine and checker

**Files:**
- Create under `ai-agents/`: `pyproject.toml`, `.gitignore` (adds `.env`), `.env.example`, `cli/`, `quiz/`, `verifier/{base,file,local}.py` (copied from `snowflake/` after Task 2), `verifier/agent.py`, `build_lessons.py`, `tests/engine/{test_no_icons,test_agent_verifier}.py`, `tests/conftest.py`

**Interfaces:**
- Produces:
  - `ai-agents-learn = "cli.main:app"`; registry `{"agent": AgentVerifier, "local": LocalVerifier}`.
  - `tests/conftest.py` fixture `fake_client` returning `FakeClient(responses: list)` whose `.messages.create(**kwargs)` records `kwargs` in `.calls` and returns the next response; helpers `text_response(text)` and `tool_response(name, input)` building objects with `.content` blocks shaped like the SDK's (`type`, `text` or `name`/`input`/`id`) and `.stop_reason`.
  - `class AgentVerifier(BaseVerifier)` with `verify(exercise_path) -> VerifyResult`, constructor arg `client_factory=None` (default builds `anthropic.Anthropic()` after `dotenv.load_dotenv(ROOT / ".env")`).
  - `agent_checks` shape: `fixed: tests/stageN/test_<id>.py`; `live: [{call: "exercises.stageN.<id>:<function>", args: [...], expect: {non_empty: true} | {startswith: "SELECT"} | {keys: [...]} | {equals: {key: value}}}]`.
  - Live calls pass the client as the first argument and set `AGENT_MODEL` in the environment.

- [ ] **Step 1: Write failing tests** in `test_agent_verifier.py`: `test_fixed_part_runs_pytest_file`; `test_scaffold_fails_fixed_check` (a scaffold raising `NotImplementedError` yields failed tests, no exception); `test_live_without_key_fails_clearly` (no key: one failed test `live call`, message names `.env` and `ANTHROPIC_API_KEY`, fixed results still present); `test_live_expectations` (one case per `non_empty`, `startswith`, `keys`, `equals` with a stub client); `test_live_skipped_when_fixed_fails` (no paid call when the fixed part fails). Copy `test_no_icons.py`.
- [ ] **Step 2:** Run `cd ai-agents && uv run pytest`. Expected: FAIL.
- [ ] **Step 3:** Implement `verifier/agent.py`. Reuse `verifier/local.py`'s `_run_pytest` for the fixed part. `pyproject.toml` deps: typer, rich, pyyaml, pytest, markdown, `anthropic`, `python-dotenv`, `snowflake-connector-python>=3.12`; `testpaths = ["tests/engine"]`.
- [ ] **Step 4:** Run. Expected: PASS. Commit `"Add the course engine and agent checker to the AI agents course"`.

### Task 9: AI agents Stages 0 and 1

**Files:**
- Create under `ai-agents/`: `lessons/stage0/{what_is_agent,context_rules,tools_mcp,agent_dbt_snowflake,verify_output,safety,cortex_code}.md` and `.html` (move the six demo lessons into Markdown, all in Stage 0); `lessons/stage1/{messages_api,structured_output}.md` and `.html`; `exercises/stage1/{first_call,system_prompt,structured_output}.py` and `originals/`; `tests/stage1/test_{first_call,system_prompt,structured_output}.py`; `hints/stage1/*.md`; `quiz/stage0.yaml`, `quiz/stage1.yaml`; `tests/engine/solutions/stage1/*.py`; `tests/engine/test_fixed_tests.py`; `tests/engine/test_curriculum_files.py`
- Delete: `ai-agents/lessons/stage1/{agent_dbt_snowflake,verify_output,safety}.html` (moved to Stage 0)
- Modify: `ai-agents/curriculum.yaml`

Exercise contracts (exact):
- `first_call.ask(client, question: str) -> str`: one `client.messages.create` with `model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5")`, `max_tokens=512`, `messages=[{"role": "user", "content": question}]`; returns the first text block. Live: `args: ["Name one Snowflake warehouse size."]`, `expect: {non_empty: true}`.
- `system_prompt.ask_analyst(client, question: str) -> str` with module constant `SYSTEM` mentioning Snowflake and "reply with SQL only". Fixed asserts `system=SYSTEM` was sent. Live: `args: ["Count the rows in RAW_ORDERS."]`, `expect: {startswith: "SELECT"}` after `strip().upper()`.
- `structured_output.parse_question(client, question: str) -> dict` forcing tool `record_question` (`input_schema` with required `metric`, `table`, `filters`) via `tool_choice={"type": "tool", "name": "record_question"}`; returns the tool block's `input`. Live: `args: ["How many completed orders are in raw_orders?"]`, `expect: {keys: [metric, table, filters]}` and `{equals: {table: RAW_ORDERS}}` compared upper-case.

- [ ] **Step 1: Write the failing test** `test_fixed_tests.py`: for each Stage 1 exercise, run its `tests/stage1/test_<id>.py` against the matching `tests/engine/solutions/stage1/<id>.py` (via `PYTHONPATH` override) and expect all PASS, and against the scaffold and expect at least one FAIL. Plus `test_curriculum_files.py` as in Task 5, adapted to `verifier: agent`.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Write lessons, scaffolds (`raise NotImplementedError` per dbt's CLAUDE.md conventions), fixed tests (print `OUTPUT:` lines, assert messages say what to do), solutions, hints, quizzes; build HTML.
- [ ] **Step 4:** Run `uv run pytest`. Expected: PASS. Commit `"Add AI agents Stage 0 lessons and Stage 1 exercises"`.

### Task 10: AI agents drawings and README

Same as Task 7 for `ai-agents/`: one drawing per lesson (the agent loop, context window, tool call round trip, check before trust, blast radius, Cortex Code, request and response, forced tool output). README adds `.env` with `ANTHROPIC_API_KEY`, notes the Snowflake course comes first, and the cost of live checks (Haiku, fractions of a cent per check).

- [ ] **Step 1:** Render, inspect every PNG, fix, re-render.
- [ ] **Step 2:** Rebuild lessons, run `uv run pytest`. Expected: PASS. Commit `"Add AI agents Stage 0-1 drawings and the course README"`.

### Task 11: Site registration and hero

**Files:**
- Modify: `build.py` (blurbs for `snowflake` and `ai-agents` without "Demo course."; meta description, `og:image:alt` and hero alt text name five courses and real exercise counts), `assets/draw.py` (both `courses=` lists get `snowflake` and `ai-agents` with counts from the built curriculum), `README.md` (course table and wording), `course.md` (both courses listed as hands-on), `GLOSSARY.md` (drop "Being retired" from **Demo course** once none remain: replace the sentence with "None remain.")
- Regenerated: `curriculum.yaml`, `index.html`, `assets/hero.webp`, `assets/og.png`

- [ ] **Step 1:** Run `uv run build.py`. Expected: `5 courses` and no missing files.
- [ ] **Step 2:** Run `uv run --with playwright assets/draw.py`; open both images; fix overlaps; re-render.
- [ ] **Step 3:** Run `node --test netlify/ask.test.mjs`. Expected: PASS.
- [ ] **Step 4:** Commit `"List Snowflake and AI agents as full courses on the site"`.

### Task 12: Live smoke test on real accounts (manual)

Needs a fresh Snowflake Enterprise trial and an Anthropic key. Not automatable (ADR 0001, 0002).

- [ ] **Step 1:** In `snowflake/`, for each exercise: run `v` on the scaffold (expect FAIL with a readable message), paste hint 3, run `v` (expect PASS). Confirm `workspace_file_exists` works on a shared workspace without publishing; if `LIST` on `snow://workspace/` fails, switch the rule to `SELECT ... FROM DIRECTORY` or a `GET` and update Task 3's handler and test.
- [ ] **Step 2:** Run `snowflake-learn reset`, then `snowflake-learn catch-up 1`, then verify every Stage 1 exercise passes from the solutions.
- [ ] **Step 3:** In `ai-agents/`, same loop for Stage 1 with a real key. Then remove the key and confirm the clear failure.
- [ ] **Step 4:** Record any check that needed a change; commit fixes with a message naming the exercise.
