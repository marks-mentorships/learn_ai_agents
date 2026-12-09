# Snowflake and AI Agents courses, phase 3, implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add Snowflake Stages 5 to 7 (data protection, pipelines inside Snowflake, dbt on Snowflake) and AI agents Stage 4 (guardrails), with the checker rules they need, drawings and site counts.

**Architecture:** Same engines as phases 1 and 2. The Snowflake checker gains `task_history` (polls task runs), `object_text` (substring match on a SHOW column, for task definitions and DDL) and `dbt_command` (runs dbt in a subprocess from the course's dbt project). The dbt project lives inside the Snowflake course as a folder of exercises. The agent engine gains `usage` on fake responses so budget exercises can be tested.

**Tech Stack:** phase 2 stack plus `dbt-core` and `dbt-snowflake` in `snowflake/pyproject.toml`.

**Spec:** `docs/superpowers/specs/2026-12-05-snowflake-and-ai-agents-courses-design.md`. Decision 21 is amended again: the user chose to build phase 3 before the phase 1 and 2 smoke tests; all three are smoke-tested together.

## Global Constraints

- Everything in the phase 1 and phase 2 plans' Global Constraints still holds: no Unicode category `So` characters, no co-author trailer (commit with `git commit-tree`), never stage the user's edits in root `.gitignore`, `assets/ask.css`, `assets/ask.js`, `netlify/ask.test.mjs`, `netlify/functions/ask.mjs`, draw-like-me drawings, Markdown lessons built to HTML, `exercises/` and `originals/` byte-identical, three hint levels with hint 3 a complete solution that passes the check on its own, one quiz file per stage with correct answers spread across letters, catch-up files never use `OR REPLACE` except on views.
- `LEARN_SNOWFLAKE.RAW` stays exactly as Stage 3 left it (100 / 99 / 113 rows): AI agents live checks depend on it. Exercises that change data work on copies in `LEARN_SNOWFLAKE.WORK`.
- New course objects (all inside `LEARN_SNOWFLAKE`, so `reset` drops them with the database, except users and roles): schema `RAW_DEV` (clone of `RAW`); tables `WORK.ORDERS_TT`, `WORK.ORDERS_RESTORED`, `WORK.SCRATCH` (transient), `WORK.ORDERS_SRC`, `WORK.ORDERS_CURRENT`, `WORK.CUSTOMER_CHANGES`, `WORK.GRAPH_RUNS`; stream `WORK.ORDERS_STREAM`; tasks `WORK.APPLY_ORDERS`, `WORK.GRAPH_ROOT`, `WORK.GRAPH_CHILD`, `WORK.DBT_NIGHTLY`; dynamic tables `WORK.CUSTOMER_ORDER_COUNTS`, `WORK.CUSTOMER_SCD2`; schemas `DBT_DEV`, `DBT_CI`, `DBT_PROD`; dbt project object `WORK.LEARN_DBT`; role `LEARN_TRANSFORMER` (granted to `LEARN_ROLE`); service user `LEARN_DBT` (`TYPE = SERVICE`, `DEFAULT_ROLE = LEARN_TRANSFORMER`, its own key pair `~/.snowflake/keys/learn_dbt.p8`).
- Cost hygiene: every task an exercise creates is left suspended (run once with `EXECUTE TASK`); task graph children are resumed but have no schedule; every dynamic table exercise ends with `ALTER DYNAMIC TABLE ... SUSPEND`. Lessons say why.
- Facts about Snowflake and dbt features are checked against docs.snowflake.com and docs.getdbt.com; URLs go in each task report. Anything the plan states that the docs contradict: follow the docs and report it.

## Review Focus

- `EXECUTE TASK` returns before the run finishes: the check must poll task history until a terminal state or a timeout, and say "still running" rather than "failed" on timeout. Test: `test_task_history_polls_until_terminal_state` and `test_task_history_timeout_says_still_running` (Task 1).
- dbt is missing, or `dbt build` fails: `dbt_command` reports one failed test with the last 20 lines of dbt output and the exact command to re-run by hand, no traceback. Test: `test_dbt_command_failure_shows_tail_and_command` (Task 1).
- Re-running an exercise: `undrop` and `stream_changes` must pass when run twice in a row (UNDROP fails if the name exists; a stream keeps old changes). Test: `test_rerunnable_hints_guard_their_ddl` in `test_curriculum_files.py` (Tasks 2 and 3) reads hint 3 code: `undrop` has `CREATE TABLE IF NOT EXISTS` before `DROP` and `UNDROP`; `stream_changes` replaces the source table before `CREATE OR REPLACE STREAM`. Each report gives the re-run reasoning for every Stage 5 and 6 exercise.
- `reset` after phase 3: drops `LEARN_DBT` and `LEARN_TRANSFORMER` along with the phase 2 user and role, users before roles. Test: `test_drop_course_objects_drops_dbt_user_and_transformer_role` (Task 1).
- The SQL allowlist in AI agents Stage 4 must not be fooled by a keyword inside a string literal or comment (`SELECT 'drop table x'` is allowed; `SELECT 1; DROP TABLE x` and `/* */ DELETE FROM t` are not). Test: parametrised cases in `tests/stage4/test_sql_guard.py` (Task 8).

---

### Task 1: Snowflake engine: task history, object text, dbt command, reset

**Files:**
- Modify: `snowflake/verifier/snowflake.py` (three handlers, `RULE_HANDLERS`, module docstring, `drop_course_objects`), `snowflake/cli/main.py` (reset prompt lists the new user and role), `snowflake/pyproject.toml` (add `dbt-core`, `dbt-snowflake`; pick versions that dbt Projects on Snowflake supports, from its docs)
- Test: `snowflake/tests/engine/test_snowflake_verifier.py`, `snowflake/tests/engine/test_reset_and_catch_up.py`

**Interfaces:**
- `task_history`: fields `task` (fully qualified), `expected` (default `SUCCEEDED`), `wait_seconds` (default 90), `poll_seconds` (default 5). Polls `SELECT STATE, ERROR_MESSAGE FROM TABLE(<db>.INFORMATION_SCHEMA.TASK_HISTORY(TASK_NAME => '<name>', RESULT_LIMIT => 10)) ORDER BY SCHEDULED_TIME DESC LIMIT 1` (db and bare name split from `task`) until the state is terminal (`SUCCEEDED`, `FAILED`, `CANCELLED`, `SKIPPED`) or time runs out. Pass if the state equals `expected`. Failure message includes `ERROR_MESSAGE`. Timeout message says the run is still going and to press `v` again. The sleep function is injectable for tests (`CheckContext` or module-level `_sleep`).
- `object_text`: fields like `object_property` (`show`, `name`, optional `in`, `column`) plus `contains` (case-insensitive substring, whitespace runs collapsed on both sides). For `definition` and `text` columns.
- `dbt_command`: fields `args` (list, e.g. `[build, --select, staging]`), optional `target`. Runs `[<venv>/bin/dbt, *args, --project-dir, exercises/stage7/learn_dbt, --profiles-dir, exercises/stage7/learn_dbt]` (plus `--target`) from the course root, via `shutil.which("dbt", path=<dir of sys.executable>)`, timeout 600 s. Pass on exit code 0. Failure: one test with the last 20 output lines and the command line to run by hand. Missing dbt: one test saying to run `uv sync`. The runner is injectable for tests.
- `drop_course_objects(conn)` also drops `USER IF EXISTS LEARN_DBT` and `ROLE IF EXISTS LEARN_TRANSFORMER` (users before roles).

- [ ] **Step 1: Failing tests:** `test_task_history_polls_until_terminal_state`, `test_task_history_timeout_says_still_running`, `test_task_history_failed_shows_error_message`, `test_object_text_contains_ignores_case_and_whitespace`, `test_dbt_command_passes_on_exit_zero`, `test_dbt_command_failure_shows_tail_and_command`, `test_dbt_command_missing_dbt_says_uv_sync`, `test_drop_course_objects_drops_dbt_user_and_transformer_role`.
- [ ] **Step 2:** `cd snowflake && uv run pytest`. Expected: the new tests FAIL.
- [ ] **Step 3:** Implement. `uv sync`; `uv run dbt --version` prints the chosen versions.
- [ ] **Step 4:** `uv run pytest`. Expected: PASS. Commit `"Add task history, object text and dbt rules to the Snowflake checker"`.

### Task 2: Snowflake Stage 5, Data protection

**Files:**
- Create: `snowflake/lessons/stage5/{time_travel,fail_safe,zero_copy_clone}.md` and `.html`; `snowflake/exercises/stage5/{time_travel,undrop,retention,clone_schema}.sql` and `originals/`; hints; `quiz/stage5.yaml`; `setup/catch_up/stage5.sql`
- Modify: `snowflake/curriculum.yaml`, quiz-count test

Stage id `stage_5_data_protection`, title `Stage 5 — Data protection`. All checks start with `run_file`.

| Exercise | Lesson | What the learner writes | Checks |
|---|---|---|---|
| `time_travel` | time_travel | `CREATE OR REPLACE TABLE WORK.ORDERS_TT AS SELECT * FROM RAW.RAW_ORDERS`; delete the `returned` orders; `SET del_qid = LAST_QUERY_ID();`; `CREATE OR REPLACE TABLE WORK.ORDERS_RESTORED AS SELECT * FROM WORK.ORDERS_TT BEFORE(STATEMENT => $del_qid)` | `query_value` `ORDERS_RESTORED` count = `99`; `ORDERS_TT` count = 99 minus the returned count (compute it from `snowflake/data/raw_orders.csv`) |
| `undrop` | time_travel | `CREATE TABLE IF NOT EXISTS WORK.ORDERS_TT ...`; `DROP TABLE WORK.ORDERS_TT; UNDROP TABLE WORK.ORDERS_TT;` re-runnable | `object_exists` `TABLES` `ORDERS_TT` in `SCHEMA LEARN_SNOWFLAKE.WORK`; `query_value` `SHOW TABLES HISTORY LIKE 'ORDERS_TT' IN SCHEMA LEARN_SNOWFLAKE.WORK` then a `RESULT_SCAN` count where `"dropped_on" IS NOT NULL` is at least 1 (use `query_value` with an `IFF(...,'yes','no')` = `yes`) |
| `retention` | fail_safe | `ALTER TABLE WORK.ORDERS_RESTORED SET DATA_RETENTION_TIME_IN_DAYS = 7`; `CREATE TRANSIENT TABLE IF NOT EXISTS WORK.SCRATCH (ID INT) DATA_RETENTION_TIME_IN_DAYS = 0` | `object_property` `TABLES` `ORDERS_RESTORED` `retention_time` = `7`; `object_property` `TABLES` `SCRATCH` `kind` = `TRANSIENT`; `retention_time` = `0` |
| `clone_schema` | zero_copy_clone | `CREATE SCHEMA IF NOT EXISTS LEARN_SNOWFLAKE.RAW_DEV CLONE LEARN_SNOWFLAKE.RAW`; `DELETE FROM LEARN_SNOWFLAKE.RAW_DEV.RAW_ORDERS WHERE ID <= 10` (ids run 1 to 99, so a re-run deletes nothing) | `query_value` `RAW_DEV.RAW_ORDERS` count = `89`; `RAW.RAW_ORDERS` count = `99` |

- Lessons cover: Time Travel `AT`/`BEFORE` with `OFFSET`, `TIMESTAMP`, `STATEMENT`; retention limits by edition (trial is Enterprise, up to 90 days); Fail-safe is 7 days, not user-accessible, and costs storage; transient and temporary tables have no Fail-safe; clones share storage until changed; what a database or schema clone copies and what it does not (check the docs on internal named stages and pipes).
- `stage5.sql` builds the end state of all four exercises with `IF NOT EXISTS` and guarded DML (no `OR REPLACE`).
- [ ] **Step 1:** Add items; `uv run pytest`. Expected: curriculum-file tests FAIL.
- [ ] **Step 2:** Write content and `stage5.sql`. Build HTML.
- [ ] **Step 3:** `uv run pytest`, `uv run snowflake-learn list`. Expected: PASS, Stage 5 listed. Commit `"Add Snowflake Stage 5: data protection"`.

### Task 3: Snowflake Stage 6, Pipelines inside Snowflake

**Files:**
- Create: `snowflake/lessons/stage6/{streams,tasks,dynamic_tables}.md` and `.html`; `snowflake/exercises/stage6/{stream_changes,task_merge,task_graph,dynamic_table,scd2_dynamic}.sql` and `originals/`; hints; `quiz/stage6.yaml`; `setup/catch_up/stage6.sql`
- Modify: `snowflake/curriculum.yaml`, quiz-count test

Stage id `stage_6_pipelines`, title `Stage 6 — Pipelines inside Snowflake`.

| Exercise | Lesson | What the learner writes | Checks (after `run_file`) |
|---|---|---|---|
| `stream_changes` | streams | `CREATE OR REPLACE TABLE WORK.ORDERS_SRC AS SELECT * FROM RAW.RAW_ORDERS`; `CREATE OR REPLACE STREAM WORK.ORDERS_STREAM ON TABLE WORK.ORDERS_SRC`; insert 3 new orders (ids 1001-1003); update the status of order 1 | `query_value` stream rows with `METADATA$ACTION = 'INSERT' AND NOT METADATA$ISUPDATE` = `3`; rows with `METADATA$ISUPDATE` = `2` |
| `task_merge` | tasks | `CREATE TABLE IF NOT EXISTS WORK.ORDERS_CURRENT LIKE WORK.ORDERS_SRC`; `CREATE OR REPLACE TASK WORK.APPLY_ORDERS WAREHOUSE = LEARN_WH SCHEDULE = '60 MINUTE' WHEN SYSTEM$STREAM_HAS_DATA('LEARN_SNOWFLAKE.WORK.ORDERS_STREAM') AS MERGE INTO WORK.ORDERS_CURRENT ... USING WORK.ORDERS_STREAM ...`; `EXECUTE TASK WORK.APPLY_ORDERS` (left suspended) | `object_text` `TASKS` `APPLY_ORDERS` `condition` contains `SYSTEM$STREAM_HAS_DATA`; `object_property` `state` = `suspended`; `task_history` `LEARN_SNOWFLAKE.WORK.APPLY_ORDERS` = `SUCCEEDED`; `query_value` `ORDERS_CURRENT` count where id in 1001-1003 = `3` |
| `task_graph` | tasks | root `WORK.GRAPH_ROOT` (no schedule, suspended) and `CREATE TABLE IF NOT EXISTS WORK.GRAPH_RUNS (RAN_AT TIMESTAMP_LTZ)`; child `WORK.GRAPH_CHILD ... AFTER WORK.GRAPH_ROOT AS INSERT INTO WORK.GRAPH_RUNS SELECT CURRENT_TIMESTAMP()`; resume the child; `EXECUTE TASK WORK.GRAPH_ROOT` | `object_text` `TASKS` `GRAPH_CHILD` `predecessors` contains `GRAPH_ROOT`; `task_history` `LEARN_SNOWFLAKE.WORK.GRAPH_CHILD` = `SUCCEEDED` (verify in the docs whether the child must be resumed for `EXECUTE TASK` on the root to run it; follow the docs) |
| `dynamic_table` | dynamic_tables | `CREATE OR REPLACE DYNAMIC TABLE WORK.CUSTOMER_ORDER_COUNTS TARGET_LAG = '1 hour' WAREHOUSE = LEARN_WH AS SELECT USER_ID, COUNT(*) AS ORDER_COUNT FROM RAW.RAW_ORDERS GROUP BY USER_ID`; then `ALTER DYNAMIC TABLE ... SUSPEND` | `object_exists` `DYNAMIC TABLES` `CUSTOMER_ORDER_COUNTS` in `SCHEMA LEARN_SNOWFLAKE.WORK`; `query_value` row count = distinct `user_id` in `raw_orders.csv`; `object_property` `target_lag` = `1 hour` (confirm the SHOW column value format in the docs) |
| `scd2_dynamic` | dynamic_tables | the scaffold ships `WORK.CUSTOMER_CHANGES` (customer_id, email, changed_at) with 8 rows for 5 customers; the learner writes `WORK.CUSTOMER_SCD2` as a dynamic table with `VALID_FROM`, `VALID_TO` (`LEAD` over `changed_at`), `IS_CURRENT`; then suspends it | `query_value` row count = `8`; count where `IS_CURRENT` = `5`; count where `IS_CURRENT AND VALID_TO IS NOT NULL` = `0` |

- Dynamic tables use the default `INITIALIZE = ON_CREATE`, so the first refresh is done by the time `CREATE` returns; confirm in the docs and say so in the lesson. If not synchronous, the check uses a `query_value` that the hint tells the learner to re-check after a minute.
- Lessons cover: stream offsets and when a stream is consumed (DML in a transaction, not a SELECT), stale streams, `SYSTEM$STREAM_HAS_DATA` skipping runs for free, serverless vs warehouse tasks, task graphs and finalizers, dynamic tables vs streams and tasks, target lag, refresh modes, why every exercise suspends what it creates.
- `stage6.sql` builds the end state (tables, stream, suspended tasks, suspended dynamic tables) without `OR REPLACE` and without running tasks.
- [ ] **Step 1:** Add items; `uv run pytest`. Expected: FAIL.
- [ ] **Step 2:** Write content and `stage6.sql`. Build HTML.
- [ ] **Step 3:** `uv run pytest`. Expected: PASS. Commit `"Add Snowflake Stage 6: pipelines inside Snowflake"`.

### Task 4: Snowflake Stage 7a, dbt on Snowflake locally

**Files:**
- Create: `snowflake/exercises/stage7/learn_dbt/` (a dbt project: `dbt_project.yml` name `learn_snowflake`, `profiles.yml`, `models/staging/{_sources.yml,stg_customers.sql,stg_orders.sql,stg_payments.sql}`, `models/marts/{customer_orders.sql,customer_order_counts_dt.sql,orders.sql}`) and the same tree under `originals/stage7/learn_dbt/`; `snowflake/exercises/stage7/dbt_user.sql`, `ci_clone.sql` and originals; lessons `stage7/{dbt_snowflake_setup,dbt_materializations,dbt_ci_clone}.md` and `.html`; hints; `quiz/stage7.yaml`; `setup/catch_up/stage7.sql`
- Modify: `snowflake/curriculum.yaml`, quiz-count test, `snowflake/.gitignore` (`exercises/stage7/learn_dbt/{target,logs,dbt_packages}/`)

Stage id `stage_7_dbt`, title `Stage 7 — dbt on Snowflake`. Only the file each exercise names is a TODO scaffold; every other file in `learn_dbt/` ships complete. Confirm that `reset` and the originals byte-identity test handle nested paths; extend them if not.

- `profiles.yml` (committed, no secrets): profile `learn_snowflake`, targets `dev` (schema `DBT_DEV`), `ci` (schema `DBT_CI`), `prod` (schema `DBT_PROD`); all `database: LEARN_SNOWFLAKE`, `role: LEARN_TRANSFORMER`, `warehouse: LEARN_WH`, `user: LEARN_DBT`, `authenticator: snowflake_jwt`, `account: "{{ env_var('SNOWFLAKE_ACCOUNT') }}"`, `private_key_path: "{{ env_var('LEARN_DBT_KEY', '~/.snowflake/keys/learn_dbt.p8') }}"`. The lesson shows how to find the account identifier. The checker's `dbt_command` passes the environment through.
- Models do not use dbt packages (no `dbt deps`, so dbt Projects on Snowflake needs no external access).

| Exercise | File | Lesson | Checks |
|---|---|---|---|
| `dbt_user` | `exercises/stage7/dbt_user.sql` | dbt_snowflake_setup | `run_file`; `object_exists` `ROLES` `LEARN_TRANSFORMER`; `grant_exists` `LEARN_TRANSFORMER`: `USAGE` on `DATABASE LEARN_SNOWFLAKE`, `CREATE SCHEMA` on `DATABASE LEARN_SNOWFLAKE`, `USAGE` on `SCHEMA LEARN_SNOWFLAKE.RAW`, future `SELECT` on `TABLE` in `LEARN_SNOWFLAKE.RAW`, `USAGE` on `WAREHOUSE LEARN_WH` and `LEARN_WH_LOAD`; `describe_property` `USER LEARN_DBT` `TYPE` = `SERVICE`, `DEFAULT_ROLE` = `LEARN_TRANSFORMER`, `RSA_PUBLIC_KEY_FP` startswith `SHA256:`. The scaffold also grants `SELECT` on all current tables in `RAW` (future grants do not cover tables that exist) |
| `staging_models` | `models/staging/_sources.yml` | dbt_snowflake_setup | `dbt_command` `[build, --select, staging]`; `object_exists` `VIEWS` `STG_ORDERS` in `SCHEMA LEARN_SNOWFLAKE.DBT_DEV`; `query_value` `DBT_DEV.STG_ORDERS` count = `99` |
| `permanent_mart` | `models/marts/customer_orders.sql` | dbt_materializations | `dbt_command` `[build, --select, customer_orders]`; `object_property` `TABLES` `CUSTOMER_ORDERS` in `SCHEMA LEARN_SNOWFLAKE.DBT_DEV` `kind` = `TABLE` (dbt-snowflake makes transient tables by default; the model sets `transient=false`); `query_value` on `INFORMATION_SCHEMA.QUERY_HISTORY_BY_USER(USER_NAME => 'LEARN_DBT')` that the latest `CREATE` for `CUSTOMER_ORDERS` ran on `LEARN_WH_LOAD` (`snowflake_warehouse` config) = `yes` |
| `dynamic_mart` | `models/marts/customer_order_counts_dt.sql` | dbt_materializations | `dbt_command` `[build, --select, customer_order_counts_dt]`; `object_exists` `DYNAMIC TABLES` `CUSTOMER_ORDER_COUNTS_DT` in `SCHEMA LEARN_SNOWFLAKE.DBT_DEV`; `query_value` row count = the Stage 6 distinct-user number |
| `incremental_merge` | `models/marts/orders.sql` | dbt_materializations | `dbt_command` `[build, --select, orders]` then again (two rules); `query_value` `DBT_DEV.ORDERS` count = `99`; `query_value` on query history that a `MERGE` into `DBT_DEV.ORDERS` by `LEARN_DBT` exists = `yes` |
| `ci_clone` | `exercises/stage7/ci_clone.sql` | dbt_ci_clone | `run_file` (clones `DBT_DEV` to `DBT_CI` with `CREATE OR REPLACE SCHEMA ... CLONE`, then `GRANT OWNERSHIP ON SCHEMA LEARN_SNOWFLAKE.DBT_CI TO ROLE LEARN_TRANSFORMER COPY CURRENT GRANTS`, checking in the docs what else the clone's objects need); `dbt_command` `[build, --select, orders]` with `target: ci`; `query_value` `DBT_CI.ORDERS` count = `99` |

- Lessons cover: key-pair auth for dbt and why a separate service user and role, `CREATE SCHEMA` on the database so dbt can make its schemas, transient default and Time Travel trade-off, `snowflake_warehouse` per model, `dynamic_table` materialization with `target_lag` and `snowflake_warehouse`, incremental `merge` strategy and `unique_key`, CI on a zero-copy clone (`state:modified+` and `--defer` explained in the lesson; the exercise builds one model).
- `stage7.sql` creates the role, its grants and `LEARN_DBT` without a public key (hint says to re-run `dbt_user`), and nothing dbt builds; the README says to run `dbt build` after a catch-up.
- [ ] **Step 1:** Add items; `uv run pytest`. Expected: FAIL.
- [ ] **Step 2:** Write the dbt project, content and `stage7.sql`. `uv run dbt parse --project-dir exercises/stage7/learn_dbt --profiles-dir exercises/stage7/learn_dbt` on the hint-3 solutions succeeds with `SNOWFLAKE_ACCOUNT=dummy` (parse needs no connection). Build HTML.
- [ ] **Step 3:** `uv run pytest`. Expected: PASS. Commit `"Add Snowflake Stage 7: dbt on Snowflake locally"`.

### Task 5: Snowflake Stage 7b, dbt Projects on Snowflake

**Files:**
- Create: `snowflake/exercises/stage7/{dbt_project_object,schedule_dbt}.sql` and originals; lesson `stage7/dbt_projects_on_snowflake.md` and `.html`; hints
- Modify: `snowflake/curriculum.yaml` (items appended to `stage_7_dbt`), `quiz/stage7.yaml` (add 2 questions), `setup/catch_up/stage7.sql` only if needed, quiz-count test

| Exercise | Lesson | What the learner writes | Checks |
|---|---|---|---|
| `dbt_project_object` | dbt_projects_on_snowflake | push `learn_dbt/` into the course workspace under `learn_dbt/` (the phase 1 sequence: `ADD LIVE VERSION FROM LAST`, one `PUT ... AUTO_COMPRESS = FALSE OVERWRITE = TRUE` per folder, `COMMIT`); `CREATE DBT PROJECT IF NOT EXISTS LEARN_SNOWFLAKE.WORK.LEARN_DBT FROM '<workspace path>'`; `EXECUTE DBT PROJECT LEARN_SNOWFLAKE.WORK.LEARN_DBT ARGS = 'build --target prod'` | `run_file`; `object_exists` `DBT PROJECTS` `LEARN_DBT` in `SCHEMA LEARN_SNOWFLAKE.WORK`; `query_value` `DBT_PROD.ORDERS` count = `99` |
| `schedule_dbt` | dbt_projects_on_snowflake | `CREATE OR REPLACE TASK WORK.DBT_NIGHTLY WAREHOUSE = LEARN_WH SCHEDULE = 'USING CRON 0 6 * * * UTC' AS EXECUTE DBT PROJECT ...`; `EXECUTE TASK` once; left suspended | `run_file`; `object_text` `TASKS` `DBT_NIGHTLY` `definition` contains `EXECUTE DBT PROJECT`; `task_history` `LEARN_SNOWFLAKE.WORK.DBT_NIGHTLY` = `SUCCEEDED` with `wait_seconds: 300` |

- Before writing, read the dbt Projects on Snowflake docs and record in the report: the exact `CREATE DBT PROJECT` source syntax for a workspace path, how `profiles.yml` is used inside Snowflake (which fields are required and which are ignored, and whether `env_var` without a default breaks it; if it does, give `SNOWFLAKE_ACCOUNT` a default in `profiles.yml`), which role the run uses, whether trial accounts can use the feature, and the supported dbt Core versions (Task 1 pinned local versions to match).
- The lesson compares local dbt with dbt Projects on Snowflake (where it runs, auth, scheduling, logs) and points to the course workspace view in Snowsight.
- [ ] **Step 1:** Add items; `uv run pytest`. Expected: FAIL.
- [ ] **Step 2:** Write content. Build HTML.
- [ ] **Step 3:** `uv run pytest`. Expected: PASS. Commit `"Add Snowflake Stage 7: dbt Projects on Snowflake"`.

### Task 6: Snowflake Stage 5 to 7 drawings and README

Same as phase 2 Task 5: one drawing per lesson (10) plus `time_travel` (timeline with the delete statement and `BEFORE`), `task_merge` (table to stream to task to target) and `ci_clone` (DBT_DEV cloned to DBT_CI, one model rebuilt), embedded in the lesson each exercise links to. Real names and numbers only. Open every PNG and fix before committing. README: stage list rows for 5 to 7, the `[learn_dbt]` key and `SNOWFLAKE_ACCOUNT` setup, `uv sync` pulling dbt, which checks run dbt and how long they take, credits used by tasks and dynamic tables and why they are left suspended. Commit `"Add Snowflake Stage 5-7 drawings"`.

### Task 7: Agent engine: usage on fakes

**Files:**
- Modify: `ai-agents/tests/conftest.py`
- Test: `ai-agents/tests/engine/test_fakes.py` (create if the fakes have no self-test file; otherwise extend the existing one)

**Interfaces:**
- `text_response(text, stop_reason="end_turn", input_tokens=100, output_tokens=20)` and `tool_response(name, input, tool_id="toolu_fake_1", input_tokens=100, output_tokens=20)` set `response.usage.input_tokens` and `response.usage.output_tokens`. Existing calls keep working.
- [ ] **Step 1:** Failing test `test_fake_responses_carry_usage`. Run. Expected: FAIL.
- [ ] **Step 2:** Implement. `uv run pytest`. Expected: PASS. Commit `"Give fake Claude responses token usage"`.

### Task 8: AI agents Stage 4, Guardrails

**Files:**
- Create: `ai-agents/lessons/stage4/{defense_in_depth,budgets_approval}.md` and `.html`, `exercises/stage4/{sql_guard,session_guard,token_budget,human_approval}.py` and `originals/`, `tests/stage4/test_*.py`, `tests/engine/solutions/stage4/*.py`, hints, `quiz/stage4.yaml`
- Modify: `ai-agents/curriculum.yaml`, `tests/engine/test_fixed_tests.py`, quiz-count tests

Stage id `stage_4_guardrails`, title `Stage 4 — Guardrails`. Self-contained scaffolds as in Stage 3; model, `max_tokens = 1024`, `SYSTEM` and loop rules as in Stage 3.

Exercise contracts (exact):
- `sql_guard.check_sql(sql: str) -> tuple[bool, str]`: allowed only if, after removing comments (`--`, `/* */`) and the contents of single-quoted strings (with `''` escapes) and double-quoted identifiers, there is exactly one statement (one optional trailing `;`) whose first word is `SELECT`, `WITH`, `SHOW`, `DESCRIBE`, `DESC` or `EXPLAIN`, and no word from `INSERT UPDATE DELETE MERGE CREATE DROP ALTER GRANT REVOKE TRUNCATE COPY PUT GET CALL EXECUTE USE UNDROP` appears. The reason names the rule broken. `sql_guard.guarded_run_sql(conn, sql, limit=50) -> dict` returns `{"error": reason}` without touching `conn` when not allowed, otherwise the Stage 2 `run_sql` result. Live: `with: [snowflake]`, `call: ...:guarded_run_sql`, `args: ["DELETE FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"]`, `expect: {keys: [error]}`. Fixed tests: parametrised allowed and blocked cases including `SELECT 'drop table x'`, `select 1 -- delete`, `SELECT 1; DROP TABLE x`, `/* hi */ DELETE FROM t`, `WITH x AS (SELECT 1) SELECT * FROM x`, `show tables`, empty string.
- `session_guard.prepare(conn) -> dict` runs `USE ROLE LEARN_READER`, `USE WAREHOUSE LEARN_WH`, `ALTER SESSION SET STATEMENT_TIMEOUT_IN_SECONDS = 30`, `ALTER SESSION SET QUERY_TAG = 'learn-agent'`, then reads back `SELECT CURRENT_ROLE(), CURRENT_WAREHOUSE()` and `SHOW PARAMETERS LIKE 'STATEMENT_TIMEOUT_IN_SECONDS' IN SESSION` and returns `{"role", "warehouse", "timeout"}` (timeout as `int`). Live: `with: [snowflake]`, `expect: {equals: {role: LEARN_READER, warehouse: LEARN_WH, timeout: 30}}`. Check in the docs whether `USE ROLE LEARN_READER` works for the learner's own login when `LEARN_READER` is only reachable through `LEARN_ROLE` granted to `SYSADMIN`; if it does not, the lesson and README tell learners to run this check with `SNOWFLAKE_CONNECTION=learn_svc` and the live check says so on failure.
- `token_budget.run_agent(client, conn, question, max_turns=8, max_total_tokens=20000) -> dict` returns `{"answer", "turns", "stop", "tokens"}` where `tokens` sums `usage.input_tokens + usage.output_tokens` over every call; when the running total exceeds the budget after a call, it stops with `stop: "budget"` before running that call's tools. Tool calls go through `check_sql` (shipped ready-made in the scaffold). Live: `with: [client, snowflake]`, `args: ["How many rows are in LEARN_SNOWFLAKE.RAW.RAW_ORDERS?"]`, `expect: {contains: {answer: "99"}, equals: {stop: end_turn}}`.
- `human_approval.run_agent(client, conn, question, approve, max_turns=8) -> dict` calls `approve(sql: str) -> bool` before every `run_sql`; on `False` the tool result is `{"type": "tool_result", "tool_use_id": ..., "content": "The user did not approve this query.", "is_error": True}` and the loop continues; `describe_table` needs no approval. Fixed only.
- Lessons: defense in depth (role and warehouse limits in Snowflake first, the allowlist second, why a regex guard alone is not enough), the `LEARN_READER` service user from Snowflake Stage 2, statement timeouts and query tags for finding agent queries in query history, token budgets from `usage`, human approval for anything costly, and that Claude Code and Cursor ask before running commands for the same reason. Cost note from the README pricing.
- [ ] **Step 1:** Add items and fixed-test cases (solutions pass, scaffolds fail). Run. Expected: FAIL.
- [ ] **Step 2:** Write content. Build HTML.
- [ ] **Step 3:** `uv run pytest`. Expected: PASS. Commit `"Add AI agents Stage 4: guardrails"`.

### Task 9: AI agents Stage 4 drawings and README

One drawing per lesson (2) plus `sql_guard` (the stripped SQL with the blocked word highlighted) and `human_approval` (the loop with an approve gate before `run_sql`). README: Stage 4 row, live checks that touch Snowflake, the `learn_svc` note from `session_guard` if the docs check required it, cost of the `token_budget` live check. Commit `"Add AI agents Stage 4 drawings"`.

### Task 10: Site counts

Same as phase 2 Task 10, deriving every count from the two `curriculum.yaml` files. Commit `"Update the site for Snowflake Stages 5-7 and AI agents Stage 4"`.

### Task 11: Live smoke test (manual, for the user)

Phase 1 and 2 smoke tests, plus: `catch-up 7` on a fresh trial; every Stage 5 to 7 exercise from hint 3 (Stage 7 after creating the `learn_dbt` key and setting `SNOWFLAKE_ACCOUNT`); AI agents Stage 4 with a real key. Record fixes in commits naming the exercise.
