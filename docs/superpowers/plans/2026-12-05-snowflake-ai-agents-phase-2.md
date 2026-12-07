# Snowflake and AI Agents courses, phase 2, implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add Snowflake Stages 2 to 4 (access control, loading data, Snowflake SQL) and AI agents Stages 2 and 3 (tools, the agent loop), with the checker rules they need, drawings and site counts.

**Architecture:** Same engines as phase 1. The Snowflake checker gains three rule types (`grant_exists`, `describe_property`, `stage_file_exists`); catch-up runs per-stage delta files in order. The agent checker gains live-call resources (`with: [client, snowflake]`) and a `contains` expectation, so agent exercises can query the tables the learner loaded in Snowflake Stage 3.

**Tech Stack:** unchanged from phase 1 (`snowflake-connector-python>=5.0`, `anthropic`, `python-dotenv`, uv, Node + Playwright for drawings).

**Spec:** `docs/superpowers/specs/2026-12-05-snowflake-and-ai-agents-courses-design.md`. Decision 21 is amended: the user chose to build phase 2 before the phase 1 live smoke test; both smoke tests run together at the end.

## Global Constraints

- Everything in the phase 1 plan's Global Constraints still holds: no Unicode category `So` characters, no co-author trailer, never stage the user's edits in root `.gitignore`, `assets/ask.css`, `assets/ask.js`, `netlify/ask.test.mjs`, `netlify/functions/ask.mjs`, draw-like-me drawings, Markdown lessons built to HTML, `exercises/` and `originals/` byte-identical, three hint levels, one quiz file per stage.
- New course objects: schema `LEARN_SNOWFLAKE.RAW`; roles `LEARN_READER` (granted to `LEARN_ROLE`); service user `LEARN_SVC` (`TYPE = SERVICE`, `DEFAULT_ROLE = LEARN_READER`); file format `LEARN_SNOWFLAKE.RAW.CSV_FMT`, `LEARN_SNOWFLAKE.RAW.JSON_FMT`; internal stage `LEARN_SNOWFLAKE.RAW.LANDING`; tables `RAW.RAW_CUSTOMERS` (100 rows), `RAW.RAW_ORDERS` (99 rows), `RAW.RAW_PAYMENTS` (113 rows), `RAW.ORDER_EVENTS` (one `VARIANT` column `V`); view `WORK.LATEST_ORDER_STATUS`.
- Data files are copies of `dbt/data/raw_{customers,orders,payments}.csv` in `snowflake/data/`, plus `snowflake/data/order_events.json` and `snowflake/data/bad_orders.csv` created in Tasks 4 and 3.
- Loading runs on `LEARN_WH_LOAD`; everything else on `LEARN_WH`.
- Agent exercises use DB-API cursors only: `cur = conn.cursor(); cur.execute(sql); cur.description; cur.fetchmany(n)`.
- Live agent calls that need Snowflake use the connection from `SNOWFLAKE_CONNECTION`, default `learn`, the same as the Snowflake checker.
- Facts about Snowflake features are checked against docs.snowflake.com by web search; URLs go in each task report.

## Review Focus

- A learner runs `catch-up 4` on a fresh trial: every delta file from stage 0 to 4 runs in order; a failure in one file (for example the workspace) is reported and the later files still run; the command exits non-zero if any failed. Test: `test_catch_up_runs_every_stage_and_continues_after_a_failure` (Task 1).
- `SHOW FUTURE GRANTS IN SCHEMA` names its columns `grant_on` and `grant_to`, while `SHOW GRANTS TO ROLE` uses `granted_on` and `granted_to`: `grant_exists` must accept both. Test: `test_grant_exists_reads_future_grant_columns` (Task 1).
- An agent live call that lists `snowflake` in `with` but cannot connect: one failed test naming `~/.snowflake/connections.toml` and the connection name, no Claude call made, no traceback. Test: `test_live_snowflake_connect_failure_is_one_clear_test` (Task 6).
- A live call with `with: [snowflake]` only must not need `ANTHROPIC_API_KEY` and must not build a Claude client. Test: `test_live_without_client_needs_no_key` (Task 6).
- A tool that raises inside the agent loop: the loop must send a `tool_result` with `is_error: true` and the error text, and keep going, not crash. Test: `test_tool_error_becomes_error_result` in `tests/stage3/test_tool_errors.py` (Task 8).

---

### Task 1: Snowflake engine: new rules, delta catch-up, reset

**Files:**
- Modify: `snowflake/verifier/snowflake.py` (three handlers, `RULE_HANDLERS`, module docstring, `drop_course_objects`), `snowflake/cli/main.py` (`catch_up`, reset prompt), `snowflake/setup/catch_up/stage1.sql` (Stage 1 delta only)
- Test: `snowflake/tests/engine/test_snowflake_verifier.py`, `snowflake/tests/engine/test_reset_and_catch_up.py`

**Interfaces:**
- Produces rule types:
  - `grant_exists`: fields `role`, `privilege`, `on` (object type, e.g. `SCHEMA`, `TABLE`, `ROLE`), `name` (object name suffix match, case-insensitive), optional `future: true` with `schema` (runs `SHOW FUTURE GRANTS IN SCHEMA {schema}` and matches `grantee_name == role`). Without `future`, runs `SHOW GRANTS TO ROLE {role}`. Reads `granted_on` or `grant_on`.
  - `describe_property`: fields `describe` (e.g. `USER LEARN_SVC`), `property`, and one of `expected` (uses `_same`) or `startswith` (case-insensitive) or `not_null: true`. Runs `DESC {describe}`; reads column `property` and the value from `value` (`DESC USER`) or `property_value` (`DESC FILE FORMAT`).
  - `stage_file_exists`: fields `stage` (e.g. `@LEARN_SNOWFLAKE.RAW.LANDING`), `path` (suffix match, `.gz` allowed after it). Runs `LIST {stage}`.
- `drop_course_objects(conn)` also drops `USER IF EXISTS LEARN_SVC` and `ROLE IF EXISTS LEARN_READER`.
- `catch-up N` runs `stage0.sql` .. `stageN.sql` in order; each file holds only its own stage's objects.

- [ ] **Step 1: Write failing tests** with the existing fakes: `test_grant_exists_matches_role_grant`, `test_grant_exists_reads_future_grant_columns`, `test_grant_exists_reports_missing_grant` (message names role, privilege and object), `test_describe_property_expected_startswith_not_null`, `test_stage_file_exists_accepts_gz_suffix`, `test_drop_course_objects_drops_service_user_and_reader_role`, `test_catch_up_runs_every_stage_and_continues_after_a_failure`, `test_catch_up_missing_stage_file_lists_available`.
- [ ] **Step 2:** `cd snowflake && uv run pytest`. Expected: the new tests FAIL.
- [ ] **Step 3:** Implement. Strip `stage1.sql` to the `LEARN_WH_LOAD` block (keep its header comment style, `USE ROLE ACCOUNTADMIN;` at the top). The live-version COMMIT/ABORT hint stays on a workspace failure. Reset prompt lists `LEARN_SVC` and `LEARN_READER`.
- [ ] **Step 4:** `uv run pytest`. Expected: PASS. Commit `"Add grant, describe and stage rules and per-stage catch-up to the Snowflake checker"`.

### Task 2: Snowflake Stage 2, Access control

**Files:**
- Create: `snowflake/lessons/stage2/{roles_grants,least_privilege,key_pair_auth}.md` and `.html`; `snowflake/exercises/stage2/{reader_role,schema_grants,service_user}.sql` and `originals/`; `snowflake/hints/stage2/*.md`; `snowflake/quiz/stage2.yaml`; `snowflake/setup/catch_up/stage2.sql`
- Modify: `snowflake/curriculum.yaml`, `snowflake/tests/engine/test_curriculum_files.py` (quiz counts)

Stage id `stage_2_access_control`, title `Stage 2 — Access control`. Checks (all start with `run_file`):

| Exercise | Lesson | Checks |
|---|---|---|
| `reader_role` | roles_grants | `object_exists` show `ROLES` name `LEARN_READER`; `grant_exists` role `LEARN_ROLE` privilege `USAGE` on `ROLE` name `LEARN_READER` |
| `schema_grants` | least_privilege | `object_exists` show `SCHEMAS` name `RAW` in `DATABASE LEARN_SNOWFLAKE`; `grant_exists` role `LEARN_READER` `USAGE` on `DATABASE` `LEARN_SNOWFLAKE`; `USAGE` on `SCHEMA` `LEARN_SNOWFLAKE.RAW`; `USAGE` on `WAREHOUSE` `LEARN_WH`; `grant_exists` future `SELECT` on `TABLE` in schema `LEARN_SNOWFLAKE.RAW` for `LEARN_READER` |
| `service_user` | key_pair_auth | `describe_property` `USER LEARN_SVC` `TYPE` expected `SERVICE`; `DEFAULT_ROLE` expected `LEARN_READER`; `RSA_PUBLIC_KEY_FP` startswith `SHA256:`; `query_value` `SHOW GRANTS TO USER LEARN_SVC; SELECT COUNT(*) FROM TABLE(RESULT_SCAN(LAST_QUERY_ID())) WHERE "role" = 'LEARN_READER'` expected `1` |

- `service_user`: the lesson has the learner make a key pair outside the repo (`openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out ~/.snowflake/keys/learn_svc.p8 -nocrypt`, then `openssl rsa -in ~/.snowflake/keys/learn_svc.p8 -pubout`), paste the public key body into the scaffold, and add a `[learn_svc]` block to `connections.toml` (`authenticator = "SNOWFLAKE_JWT"`, `private_key_file`). Add `*.p8` to `snowflake/.gitignore`. `RESULT_SCAN` needs a warehouse: the scaffold starts with `USE WAREHOUSE LEARN_WH;`.
- [ ] **Step 1:** Add the items to `curriculum.yaml`; run `uv run pytest`. Expected: curriculum-file tests FAIL (missing files).
- [ ] **Step 2:** Write lessons, scaffolds (TODO comments, no answers), originals, hints (hint 3 is the full solution), quiz, `stage2.sql` (equal in effect to the hint-3 solutions except the public key: catch-up creates `LEARN_SVC` without `RSA_PUBLIC_KEY` and prints nothing about it; the hint says to re-run `service_user` after a catch-up). Build HTML.
- [ ] **Step 3:** `uv run pytest`, `uv run snowflake-learn list`. Expected: PASS, Stage 2 listed. Commit `"Add Snowflake Stage 2: access control"`.

### Task 3: Snowflake Stage 3, Loading data

**Files:**
- Create: `snowflake/data/raw_{customers,orders,payments}.csv` (copies), `snowflake/data/bad_orders.csv` (5 rows: 3 valid, 2 with a non-date `order_date`), `snowflake/lessons/stage3/{stages_formats,copy_into,snowpipe}.md` and `.html`, `snowflake/exercises/stage3/{stage_and_format,put_files,copy_raw,copy_errors,infer_schema}.sql` and `originals/`, hints, `quiz/stage3.yaml`, `setup/catch_up/stage3.sql`
- Modify: `snowflake/curriculum.yaml`, quiz-count test

Stage id `stage_3_loading_data`, title `Stage 3 — Loading data`. Snowpipe is lesson only.

| Exercise | Lesson | Checks (after `run_file`) |
|---|---|---|
| `stage_and_format` | stages_formats | `object_exists` `FILE FORMATS` `CSV_FMT` in `SCHEMA LEARN_SNOWFLAKE.RAW`; `describe_property` `FILE FORMAT LEARN_SNOWFLAKE.RAW.CSV_FMT` property `SKIP_HEADER` expected `1`; `object_exists` `STAGES` `LANDING` in `SCHEMA LEARN_SNOWFLAKE.RAW` |
| `put_files` | stages_formats | `stage_file_exists` `@LEARN_SNOWFLAKE.RAW.LANDING` for `raw_customers.csv`, `raw_orders.csv`, `raw_payments.csv` |
| `copy_raw` | copy_into | `query_value` `SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_CUSTOMERS` = `100`; `RAW_ORDERS` = `99`; `RAW_PAYMENTS` = `113` |
| `copy_errors` | copy_into | last statement is `COPY INTO ... VALIDATION_MODE = RETURN_ERRORS` on `bad_orders.csv`; `last_result` columns `ERROR`, `LINE` with `min_rows: 2` |
| `infer_schema` | copy_into | last statement `SELECT * FROM TABLE(INFER_SCHEMA(LOCATION => '@LEARN_SNOWFLAKE.RAW.LANDING/raw_orders.csv', FILE_FORMAT => ...))`; `last_result` columns `COLUMN_NAME`, `TYPE` with `min_rows: 4` |

- `PUT` paths are relative to the course root (`file://data/raw_orders.csv`), which `run_file` already supports. `INFER_SCHEMA` on CSV needs a format with `PARSE_HEADER = TRUE`: the exercise creates `RAW.CSV_HEADER_FMT` for it; check this against the docs.
- `copy_raw` must be safe to run twice: `CREATE OR REPLACE TABLE` is allowed here because the table is the exercise's own output, or `TRUNCATE` before `COPY`; the hint explains the load-metadata reason a second `COPY` loads 0 rows.
- [ ] **Step 1:** Add items; `uv run pytest`. Expected: FAIL.
- [ ] **Step 2:** Write content and `stage3.sql` (creates everything the hint-3 solutions create, loads the three tables). Build HTML.
- [ ] **Step 3:** `uv run pytest`. Expected: PASS. Commit `"Add Snowflake Stage 3: loading data"`.

### Task 4: Snowflake Stage 4, Snowflake SQL

**Files:**
- Create: `snowflake/data/order_events.json` (newline-delimited JSON, one object per event: `{"order_id": int, "event": "placed"|"shipped"|"completed"|"returned", "at": ISO timestamp, "items": [{"sku": str, "qty": int, "price": number}]}`; 40 orders, 2 to 4 events each, built by a small committed script `snowflake/data/make_order_events.py` with a fixed seed), lessons `stage4/{variant_json,flatten,qualify}.md` and `.html`, exercises `stage4/{load_json,query_variant,flatten_items,latest_status}.sql` and `originals/`, hints, `quiz/stage4.yaml`, `setup/catch_up/stage4.sql`
- Modify: `snowflake/curriculum.yaml`, quiz-count test

Stage id `stage_4_snowflake_sql`, title `Stage 4 — Snowflake SQL`. Expected numbers (event count, item-line count, orders per latest status) are computed by running the generator script once and are written into `curriculum.yaml` and the hints; the report shows the command and its output.

| Exercise | Lesson | Checks (after `run_file`) |
|---|---|---|
| `load_json` | variant_json | `query_value` `SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.ORDER_EVENTS` = event count |
| `query_variant` | variant_json | `last_result` columns `ORDER_ID`, `EVENT`, `AT` with `min_rows` = event count |
| `flatten_items` | flatten | `last_result` columns `ORDER_ID`, `SKU`, `QTY`, `PRICE` with `min_rows` = item-line count |
| `latest_status` | qualify | `object_exists` `VIEWS` `LATEST_ORDER_STATUS` in `SCHEMA LEARN_SNOWFLAKE.WORK`; `query_value` `SELECT COUNT(*) FROM LEARN_SNOWFLAKE.WORK.LATEST_ORDER_STATUS` = `40`; `query_value` count where `EVENT = 'completed'` = the generator's number |

- [ ] **Step 1:** Write the generator; run it; record the numbers. Add items; `uv run pytest`. Expected: FAIL.
- [ ] **Step 2:** Write content and `stage4.sql`. Build HTML.
- [ ] **Step 3:** `uv run pytest`. Expected: PASS. Commit `"Add Snowflake Stage 4: Snowflake SQL"`.

### Task 5: Snowflake Stage 2 to 4 drawings and README

Same as phase 1 Task 7: one drawing per lesson (9) plus `put_files` (local file to stage to table) and `latest_status` (QUALIFY keeping one row per order), embedded in the lesson each exercise links to. Real values only (100 / 99 / 113 rows, `LEARN_READER`, `@LEARN_SNOWFLAKE.RAW.LANDING`). Open every PNG and fix before committing. README: add the stage list rows, the `[learn_svc]` connection block (placeholders), `catch-up N` now running every stage up to N. Commit `"Add Snowflake Stage 2-4 drawings"`.

### Task 6: Agent engine: live-call resources and `contains`

**Files:**
- Modify: `ai-agents/verifier/agent.py`, `ai-agents/tests/conftest.py`
- Test: `ai-agents/tests/engine/test_agent_verifier.py`

**Interfaces:**
- Live spec gains `with`: list of `client` and/or `snowflake`, default `[client]`. Arguments are passed positionally in that order, then `args`. `snowflake` opens `snowflake.connector.connect(connection_name=os.environ.get("SNOWFLAKE_CONNECTION", "learn"))` once per verify and closes it in `finally`. The key check and the Claude client are built only when `client` is listed. Constructor gains `snowflake_factory=None` for tests.
- Expectation `contains`: a string means the result is a string containing it (casefold); a dict means each `result[key]` is a string containing the value (casefold).
- `tests/conftest.py` gains `fake_conn` returning `FakeConnection(results: dict[str, tuple[list[str], list[tuple]]] | callable)`: `.cursor()` gives a cursor whose `execute(sql)` records SQL in `conn.executed`, looks up the result by exact SQL or by calling the callable, raises the stored exception if the result is an `Exception`; `description` is a list of 7-tuples with the column name first; `fetchall()`, `fetchmany(n)`.
- [ ] **Step 1: Failing tests:** `test_live_with_client_and_snowflake_passes_both_in_order`, `test_live_without_client_needs_no_key`, `test_live_snowflake_connect_failure_is_one_clear_test`, `test_snowflake_connection_closed_after_verify`, `test_contains_on_string_and_dict`, `test_unknown_with_entry_fails_clearly`, and a `fake_conn` self-test.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement; update the module docstring example.
- [ ] **Step 4:** `uv run pytest`. Expected: PASS. Commit `"Let agent live checks use Snowflake and check contained text"`.

### Task 7: AI agents Stage 2, Tools

**Files:**
- Create: `ai-agents/lessons/stage2/{tool_schemas,tool_use_cycle}.md` and `.html`, `exercises/stage2/{sql_tools,tool_specs,tool_round_trip}.py` and `originals/`, `tests/stage2/test_*.py`, `tests/engine/solutions/stage2/*.py`, hints, `quiz/stage2.yaml`
- Modify: `ai-agents/curriculum.yaml`, `tests/engine/test_fixed_tests.py` (cover stage 2), quiz-count tests

Stage id `stage_2_tools`, title `Stage 2 — Tools`. The lesson opens by saying the stage needs Snowflake Stage 3 done (or `snowflake-learn catch-up 3`).

Exercise contracts (exact):
- `sql_tools.run_sql(conn, sql: str, limit: int = 50) -> dict` returns `{"columns": [str], "rows": [list]}` from at most `limit` rows; `sql_tools.describe_table(conn, table: str) -> dict` runs `DESCRIBE TABLE {table}` and returns `{"columns": [{"name": str, "type": str}]}`. Live: `with: [snowflake]`, `call: exercises.stage2.sql_tools:run_sql`, `args: ["SELECT COUNT(*) AS N FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"]`, `expect: {keys: [columns, rows]}`.
- `tool_specs.TOOLS` is a list of two Anthropic tool definitions named `run_sql` (required `sql`) and `describe_table` (required `table`), each with a description saying when to use it; `tool_specs.pick_tool(client, question: str) -> dict` makes one call with `tools=TOOLS`, `tool_choice={"type": "any"}` and returns `{"name": ..., "input": ...}` of the first `tool_use` block. Live: `args: ["What columns does LEARN_SNOWFLAKE.RAW.RAW_ORDERS have?"]`, `expect: {equals: {name: describe_table}}`.
- Each exercise file is self-contained: the `tool_round_trip` scaffold ships its own ready-made `TOOLS`, `run_sql` and `describe_table` (not imports from other exercises), so a broken earlier exercise cannot fail a later one.
- `tool_round_trip.answer(client, conn, question: str) -> str`: send the question with `TOOLS`, run each `tool_use` block with `sql_tools`, send all results back in one user message of `tool_result` blocks with matching `tool_use_id`, return the final text. One round trip only. Live: `with: [client, snowflake]`, `args: ["How many rows are in LEARN_SNOWFLAKE.RAW.RAW_ORDERS?"]`, `expect: {contains: "99"}`.
- Fixed tests use `fake_client` and `fake_conn`; they assert the request shapes (`tools`, `tool_choice`, `tool_result` ids and content as JSON text) and print `OUTPUT:` lines.
- [ ] **Step 1:** Add items and `test_fixed_tests.py` cases (solutions pass, scaffolds fail). Run. Expected: FAIL.
- [ ] **Step 2:** Write lessons, scaffolds, fixed tests, solutions, hints, quiz. Build HTML.
- [ ] **Step 3:** `uv run pytest`. Expected: PASS. Commit `"Add AI agents Stage 2: tools"`.

### Task 8: AI agents Stage 3, The agent loop

**Files:**
- Create: `ai-agents/lessons/stage3/{agent_loop,errors_recovery}.md` and `.html`, `exercises/stage3/{agent_loop,stop_conditions,tool_errors}.py` and `originals/`, `tests/stage3/test_*.py`, solutions, hints, `quiz/stage3.yaml`
- Modify: `ai-agents/curriculum.yaml`, `test_fixed_tests.py`, quiz-count tests

Stage id `stage_3_agent_loop`, title `Stage 3 — The agent loop`.

Exercise contracts (exact). Each scaffold ships ready-made `TOOLS` and tool functions; the learner writes the loop or the error handling.
- `agent_loop.run_agent(client, conn, question: str, max_turns: int = 8) -> dict` returns `{"answer": str, "turns": int, "stop": str}`. Loop: call the model with `TOOLS`; on `stop_reason == "tool_use"` run every tool and append results; on `end_turn` return with `stop: "end_turn"`. Live: `with: [client, snowflake]`, `args: ["Which payment method has the highest total amount in LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS?"]`, `expect: {contains: {answer: credit_card}, equals: {stop: end_turn}}` (credit_card totals 87100, from `dbt/data/raw_payments.csv`).
- `stop_conditions.run_agent(...)` same signature, plus: stops with `stop: "max_turns"` when the turn limit is hit (answer is the last text seen, or empty), and `stop: "max_tokens"` when `stop_reason == "max_tokens"`. Fixed only, no live call.
- `tool_errors.run_tool(conn, name: str, tool_input: dict, tool_use_id: str) -> dict` returns a `tool_result` block; any exception becomes `{"type": "tool_result", "tool_use_id": ..., "content": "<ExceptionType>: <message>", "is_error": True}`; unknown tool names are an error result too. `tool_errors.run_agent` uses it. Live: `with: [client, snowflake]`, `args: ["How many rows are in LEARN_SNOWFLAKE.RAW.RAW_ORDER? If that table does not exist, find the right one."]`, `expect: {equals: {stop: end_turn}, contains: {answer: "99"}}`.
- [ ] **Step 1:** Add items and fixed-test cases. Run. Expected: FAIL.
- [ ] **Step 2:** Write content. Build HTML.
- [ ] **Step 3:** `uv run pytest`. Expected: PASS. Commit `"Add AI agents Stage 3: the agent loop"`.

### Task 9: AI agents Stage 2 and 3 drawings and README

Same as phase 1 Task 10: one drawing per lesson (4) plus `tool_round_trip` and `tool_errors`. README: the Snowflake Stage 3 prerequisite, live checks that touch Snowflake, cost of a loop check (a few thousand tokens on Haiku; compute it from the pricing used in the current README). Commit `"Add AI agents Stage 2-3 drawings"`.

### Task 10: Site counts

Re-run `uv run build.py`, update blurbs in `build.py`, both `courses=` lists in `assets/draw.py`, `README.md` and `course.md` with the new counts; re-render hero and og image; open both images. Commit `"Update the site for Snowflake Stages 2-4 and AI agents Stages 2-3"`.

### Task 11: Live smoke test (manual, for the user)

Phase 1 Task 12 steps, plus: `catch-up 4` on a fresh trial; every Stage 2 to 4 exercise from hint 3; AI agents Stages 2 and 3 with a real key after Snowflake Stage 3. Record fixes in commits naming the exercise.
