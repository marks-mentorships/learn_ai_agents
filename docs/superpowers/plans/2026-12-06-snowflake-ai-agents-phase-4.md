# Snowflake and AI Agents courses, phase 4, implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add Snowflake Stages 8 to 10 (governance, performance, Python in Snowflake) and AI agents Stage 5 (MCP), with the checker rules they need, drawings and site counts.

**Architecture:** Same engines as phases 1 to 3. The Snowflake checker gains `as_role` on `query_value` (runs a query as another role, then restores the session), `policy_attached` (reads `INFORMATION_SCHEMA.POLICY_REFERENCES`) and `python_script` (runs a learner's Python file with the course venv, like `dbt_command`). The agent course gains the `mcp` Python SDK and an in-memory MCP test helper.

**Tech Stack:** phase 3 stack plus `snowflake-snowpark-python` (Snowflake course) and `mcp` (AI agents course).

**Spec:** `docs/superpowers/specs/2026-12-05-snowflake-and-ai-agents-courses-design.md`. Amendments in this phase (Task 0 of the controller, committed with this plan): decision 21 records that phase 4 is built before any smoke test; the AI agents outline swaps Stages 5 and 6, so Stage 5 is MCP and Stage 6 is Cortex Agents (Cortex Agents needs the semantic views and Cortex Analyst from Snowflake Stage 13, which come in phase 5).

**Amendments during execution (spec decision 22):** Task 2 dropped the `data_metrics` exercise, because data metric functions are not supported on trial accounts, so Stage 8 has 4 exercises. Task 1 did not add Snowpark to the course venv, because Snowpark needs connector `<5`. Instead `python_script` gained `isolated: true` (`uv run --script`), and Task 4's `customer_ltv.py` carries PEP 723 metadata. Tasks 6 and 7 use `MCPServer` (mcp 2.x) where this plan says `FastMCP`, and the server tools raise `ToolError`. `policy_attached` has no `TAG` kind; tag-based masking shows as `MASKING_POLICY`.

## Global Constraints

- Everything in the phase 1 to 3 plans' Global Constraints still holds: no Unicode category `So` characters; no co-author trailer (commit with `git commit-tree`); never stage the user's edits in root `.gitignore`, `assets/ask.css`, `assets/ask.js`, `netlify/ask.test.mjs`, `netlify/functions/ask.mjs`; draw-like-me drawings; Markdown lessons built to HTML; `exercises/` and `originals/` byte-identical; three hint levels with hint 3 a complete solution that passes the check on its own; one quiz file per stage with correct answers spread across letters; catch-up files are idempotent and never use `OR REPLACE` except on views; every task, dynamic table and serverless feature an exercise turns on is left suspended or switched off where the feature allows it.
- `LEARN_SNOWFLAKE.RAW` is never changed (100 / 99 / 113 rows; `credit_card` totals 87100). Exercises work on copies in `LEARN_SNOWFLAKE.WORK`. Phase 4 adds no users or roles; `LEARN_READER` gets read grants on a few `WORK` objects, which the database drop removes.
- New course objects (all in `LEARN_SNOWFLAKE.WORK`): tables `CUSTOMERS_PII` (100 rows: `ID`, `FIRST_NAME`, `LAST_NAME`, `EMAIL` built as `lower(first_name) || '.' || id || '@example.com'`), `ORDERS_GOV` (copy of `RAW_ORDERS`), `STATUS_ACCESS` (role to status mapping), `ORDERS_SAMPLE` (copy of `SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS`, 1,500,000 rows), `PAYMENT_TOTALS`, `CUSTOMER_LTV`; masking policies `EMAIL_MASK`, `PII_TAG_MASK`; row access policy `ORDERS_BY_STATUS`; tag `PII` (allowed values `email`, `name`); functions `ORDER_SIZE` (Python UDF); procedure `BUILD_PAYMENT_TOTALS` (Snowpark Python); workspace file `notebooks/explore_orders.ipynb` in `COURSE_WS`.
- Masking and row access policies decide with `CURRENT_ROLE()` (primary role only); the lessons explain `IS_ROLE_IN_SESSION` and secondary roles.
- Performance exercises read `SNOWFLAKE_SAMPLE_DATA.TPCH_SF1` (shared, read only) and write only to `WORK.ORDERS_SAMPLE`. Automatic clustering is suspended right after the clustering key is set (`ALTER TABLE ... SUSPEND RECLUSTER`). Search optimization is added to `ORDERS_SAMPLE` only. Query acceleration is estimated with `SYSTEM$ESTIMATE_QUERY_ACCELERATION`, never enabled on a course warehouse.
- Python UDFs and procedures use only packages in the Snowflake Anaconda channel that need no external access (trials have none); `RUNTIME_VERSION` is a version Snowflake currently supports (check the docs).
- MCP code uses the official `mcp` Python SDK (`FastMCP` for servers, `ClientSession` with `stdio_client` for clients). The MCP server's SQL goes through the Stage 4 `check_sql` guard and runs as `LEARN_READER` with secondary roles `NONE`.
- Facts about Snowflake, Snowpark and MCP features are checked against docs.snowflake.com and modelcontextprotocol.io (and the SDK README); URLs go in each task report. Where the docs contradict this plan, follow the docs and report it.

## Review Focus

- `as_role` must restore the session's original primary role and secondary roles after the query, even when the query fails, or every later rule in the same check runs as `LEARN_READER`. Test: `test_query_value_as_role_restores_role_after_failure` (Task 1).
- A masking policy that tests `IS_ROLE_IN_SESSION('ACCOUNTADMIN')` shows clear text to `LEARN_READER` over the learner's login when secondary roles are on: the `as_role` switch must also run `USE SECONDARY ROLES NONE`, so the check sees what a real `LEARN_READER`-only user sees. Test: `test_query_value_as_role_turns_off_secondary_roles` (Task 1).
- `python_script` with a script that raises: one failed test with the last 20 lines (the traceback tail) and the command to re-run, not a checker crash. Test: `test_python_script_failure_shows_tail_and_command` (Task 1).
- Serverless costs left running: a learner re-runs `clustering` and `search_optimization`. Each re-run must leave reclustering suspended and must not add a second search optimization configuration. Test: `test_performance_hints_switch_off_serverless` in `test_curriculum_files.py` (Task 3) reads hint 3: `SUSPEND RECLUSTER` after `CLUSTER BY`; `ADD SEARCH OPTIMIZATION` guarded or idempotent per the docs.
- An MCP server tool that raises (bad SQL, blocked SQL): the client must get an MCP tool result with `isError: true` and the message, not a dropped session. Test: `test_server_tool_error_is_an_error_result` in `tests/stage5/test_mcp_server.py` (Task 7).

---

### Task 1: Snowflake engine: as_role, policy_attached, python_script

**Files:**
- Modify: `snowflake/verifier/snowflake.py` (handlers, `RULE_HANDLERS`, docstring), `snowflake/pyproject.toml` (add `snowflake-snowpark-python`, a version that supports Python 3.11+; commit `uv.lock`)
- Test: `snowflake/tests/engine/test_snowflake_verifier.py`

**Interfaces:**
- `query_value` gains optional `as_role`. Before the query: read `CURRENT_ROLE()` and `CURRENT_SECONDARY_ROLES()`; run `USE ROLE <as_role>` and `USE SECONDARY ROLES NONE`. After (in `finally`): `USE ROLE <original>` and restore the secondary roles (`ALL` if the original list was non-empty, else `NONE`; check the `CURRENT_SECONDARY_ROLES()` JSON shape in the docs). The failure message names the role.
- `policy_attached`: fields `table` (fully qualified), `policy` (bare or qualified name), optional `column`, optional `kind` (`MASKING_POLICY`, `ROW_ACCESS_POLICY`, `TAG`... per the docs' `POLICY_KIND` values). Runs `SELECT POLICY_NAME, POLICY_KIND, REF_COLUMN_NAME FROM TABLE(<db>.INFORMATION_SCHEMA.POLICY_REFERENCES(REF_ENTITY_NAME => '<table>', REF_ENTITY_DOMAIN => 'table'))`. Passes if a row matches all given fields (names compared bare and case-insensitive). The failure lists the policies found.
- `python_script`: fields `script` (path from the course root; default the item's exercise file), optional `args`. Runs `[sys.executable, script, *args]` from the course root, environment passed through, timeout 300 s, output decoded `utf-8` with `errors="replace"`. Same failure shape and injectable runner as `dbt_command`.
- [ ] **Step 1: Failing tests:** `test_query_value_as_role_switches_and_restores`, `test_query_value_as_role_restores_role_after_failure`, `test_query_value_as_role_turns_off_secondary_roles`, `test_policy_attached_matches_column_policy`, `test_policy_attached_lists_found_policies_on_miss`, `test_python_script_passes_on_exit_zero`, `test_python_script_failure_shows_tail_and_command`, `test_python_script_timeout_says_did_not_finish`.
- [ ] **Step 2:** `cd snowflake && uv run pytest`. Expected: the new tests FAIL.
- [ ] **Step 3:** Implement. `uv sync`; `uv run python -c "import snowflake.snowpark; print(snowflake.snowpark.__version__)"` works.
- [ ] **Step 4:** `uv run pytest`. Expected: PASS. Commit `"Add as_role, policy and Python script rules to the Snowflake checker"`.

### Task 2: Snowflake Stage 8, Governance

**Files:**
- Create: `snowflake/lessons/stage8/{masking_policies,row_access,tags_classification,data_quality_lineage}.md` and `.html`; `snowflake/exercises/stage8/{mask_email,row_access,tag_masking,classify,data_metrics}.sql` and `originals/`; hints; `quiz/stage8.yaml`; `setup/catch_up/stage8.sql`
- Modify: `snowflake/curriculum.yaml`, quiz-count test

Stage id `stage_8_governance`, title `Stage 8 — Governance`. All checks start with `run_file`. `ROW_ACCESS` maps `LEARN_READER` to `completed` only; every other role sees every row.

| Exercise | Lesson | What the learner writes | Checks |
|---|---|---|---|
| `mask_email` | masking_policies | `CREATE TABLE IF NOT EXISTS WORK.CUSTOMERS_PII AS SELECT ...` (scaffold ships it); `CREATE MASKING POLICY IF NOT EXISTS WORK.EMAIL_MASK AS (val STRING) RETURNS STRING -> CASE WHEN CURRENT_ROLE() = 'ACCOUNTADMIN' THEN val ELSE '***MASKED***' END`; attach to `EMAIL` (re-runnable: check the docs for attaching when already attached, e.g. `SET MASKING POLICY ... FORCE`); grant `LEARN_READER` `SELECT` on the table | `policy_attached` table `LEARN_SNOWFLAKE.WORK.CUSTOMERS_PII` policy `EMAIL_MASK` column `EMAIL`; `query_value` count where `EMAIL = '***MASKED***'` as_role `LEARN_READER` = `100`; same count without `as_role` = `0` |
| `row_access` | row_access | `CREATE TABLE IF NOT EXISTS WORK.ORDERS_GOV AS SELECT * FROM RAW.RAW_ORDERS`; mapping table `WORK.STATUS_ACCESS (ROLE_NAME, STATUS)` with one row (`LEARN_READER`, `completed`) inserted only if missing; `CREATE ROW ACCESS POLICY IF NOT EXISTS WORK.ORDERS_BY_STATUS AS (status STRING) RETURNS BOOLEAN -> CURRENT_ROLE() <> 'LEARN_READER' OR EXISTS (SELECT 1 FROM WORK.STATUS_ACCESS ...)`; attach on `STATUS` (re-runnable); grant `LEARN_READER` `SELECT` on `ORDERS_GOV` | `policy_attached` kind row access policy on `ORDERS_GOV`; `query_value` count as_role `LEARN_READER` = completed count from `raw_orders.csv`; count without `as_role` = `99` |
| `tag_masking` | tags_classification | `CREATE TAG IF NOT EXISTS WORK.PII ALLOWED_VALUES 'email', 'name'`; set it on `CUSTOMERS_PII.LAST_NAME` = `name`; `CREATE MASKING POLICY IF NOT EXISTS WORK.PII_TAG_MASK ...`; `ALTER TAG WORK.PII SET MASKING POLICY WORK.PII_TAG_MASK` (re-runnable per the docs) | `query_value` `SYSTEM$GET_TAG('LEARN_SNOWFLAKE.WORK.PII', 'LEARN_SNOWFLAKE.WORK.CUSTOMERS_PII.LAST_NAME', 'COLUMN')` = `name`; `query_value` count where `LAST_NAME` is the masked value as_role `LEARN_READER` = `100` |
| `classify` | tags_classification | run classification on `WORK.CUSTOMERS_PII` the way the current docs recommend (`SYSTEM$CLASSIFY` or its replacement; check whether it needs a warehouse and how it reports), and apply the system tags | `query_value` that the semantic category tag on `EMAIL` is `EMAIL` (exact tag name and function per the docs) |
| `data_metrics` | data_quality_lineage | `ALTER TABLE WORK.CUSTOMERS_PII SET DATA_METRIC_SCHEDULE = 'TRIGGER_ON_CHANGES'`; add `SNOWFLAKE.CORE.NULL_COUNT` and `SNOWFLAKE.CORE.DUPLICATE_COUNT` on `EMAIL` (re-runnable per the docs) | `query_value` count of rows in `DATA_METRIC_FUNCTION_REFERENCES` for the table = `2`; `query_value` `SELECT SNOWFLAKE.CORE.DUPLICATE_COUNT(SELECT EMAIL FROM LEARN_SNOWFLAKE.WORK.CUSTOMERS_PII)` = `0` |

- Lessons cover: column masking, conditional masking, policy owners and `CURRENT_ROLE()` vs `IS_ROLE_IN_SESSION()` with secondary roles; row access policies with a mapping table; tags, tag lineage and tag-based masking; classification and system tags; data metric functions, schedules and the event table; access history and object dependencies in `ACCOUNT_USAGE` (lesson only, with its latency).
- Edition facts (masking, row access, tags, classification, DMFs need Enterprise; the trial is Enterprise) checked in the docs.
- `stage8.sql` builds the end state without `OR REPLACE`.
- [ ] **Step 1:** Add items; `uv run pytest`. Expected: curriculum-file tests FAIL.
- [ ] **Step 2:** Write content and `stage8.sql`. Build HTML.
- [ ] **Step 3:** `uv run pytest`, `uv run snowflake-learn list`. Expected: PASS, Stage 8 listed. Commit `"Add Snowflake Stage 8: governance"`.

### Task 3: Snowflake Stage 9, Performance

**Files:**
- Create: `snowflake/lessons/stage9/{query_profile,caching,clustering,search_and_acceleration}.md` and `.html`; `snowflake/exercises/stage9/{query_profile,result_cache,clustering,search_optimization,acceleration_estimate}.sql` and `originals/`; hints; `quiz/stage9.yaml`; `setup/catch_up/stage9.sql`
- Modify: `snowflake/curriculum.yaml`, quiz-count test

Stage id `stage_9_performance`, title `Stage 9 — Performance`. All exercises start `USE WAREHOUSE LEARN_WH;`.

| Exercise | Lesson | What the learner writes | Checks (after `run_file`) |
|---|---|---|---|
| `query_profile` | query_profile | a join and aggregate over `TPCH_SF1.ORDERS` and `TPCH_SF1.CUSTOMER`, then `SELECT * FROM TABLE(GET_QUERY_OPERATOR_STATS(<that query id>))` as the last statement (query id via a session variable) | `last_result` columns `OPERATOR_ID`, `OPERATOR_TYPE`, `OPERATOR_STATISTICS` with `min_rows: 3` |
| `result_cache` | caching | run one query twice with `USE_CACHED_RESULT` on, keeping both query ids in variables; last statement selects from `QUERY_HISTORY_BY_SESSION` the second query's row | `last_result` columns per the docs that show the reuse (for example `BYTES_SCANNED` = 0, or a column that names the reused result); pick the documented signal and write it as a `query_value` if a column value is needed |
| `clustering` | clustering | `CREATE TABLE IF NOT EXISTS WORK.ORDERS_SAMPLE AS SELECT * FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS`; `ALTER TABLE ... CLUSTER BY (O_ORDERDATE)`; `ALTER TABLE ... SUSPEND RECLUSTER`; `SELECT SYSTEM$CLUSTERING_INFORMATION(...)` | `query_value` count = `1500000`; `object_text` `TABLES` `ORDERS_SAMPLE` `cluster_by` contains `O_ORDERDATE`; `object_property` `automatic_clustering` = `OFF` |
| `search_optimization` | search_and_acceleration | `ALTER TABLE WORK.ORDERS_SAMPLE ADD SEARCH OPTIMIZATION ON EQUALITY(O_CUSTKEY)` (idempotent per the docs) | `object_property` `TABLES` `ORDERS_SAMPLE` `search_optimization` = `ON`; `last_result` from `DESCRIBE SEARCH OPTIMIZATION ON WORK.ORDERS_SAMPLE` with `min_rows: 1` |
| `acceleration_estimate` | search_and_acceleration | a large scan with a selective filter over `TPCH_SF1.LINEITEM`, then `SELECT PARSE_JSON(SYSTEM$ESTIMATE_QUERY_ACCELERATION(<query id>)):status::STRING AS STATUS` | `last_result` columns `STATUS`, `min_rows: 1` (any status passes; the lesson explains eligible vs ineligible) |

- Lessons cover: reading a query profile (spilling, pruning, exploding joins), `GET_QUERY_OPERATOR_STATS`, result cache vs warehouse cache vs metadata, micro-partitions and pruning, clustering depth and when a key is worth it, automatic clustering costs and suspending it, search optimization costs, query acceleration and scale factor. Cost note per exercise from the docs (serverless credits for search optimization build and clustering).
- `stage9.sql`: creates `ORDERS_SAMPLE` with its key, reclustering suspended, and search optimization, without `OR REPLACE`.
- [ ] **Step 1:** Add items, plus `test_performance_hints_switch_off_serverless`; `uv run pytest`. Expected: FAIL.
- [ ] **Step 2:** Write content and `stage9.sql`. Build HTML.
- [ ] **Step 3:** `uv run pytest`. Expected: PASS. Commit `"Add Snowflake Stage 9: performance"`.

### Task 4: Snowflake Stage 10, Python in Snowflake

**Files:**
- Create: `snowflake/lessons/stage10/{python_udfs,snowpark,notebooks}.md` and `.html`; `snowflake/exercises/stage10/{order_size_udf.sql,payment_totals_proc.sql,customer_ltv.py,explore_orders.ipynb,push_notebook.sql}` and `originals/`; hints; `quiz/stage10.yaml`; `setup/catch_up/stage10.sql`
- Modify: `snowflake/curriculum.yaml`, quiz-count test

Stage id `stage_10_python`, title `Stage 10 — Python in Snowflake`.

| Exercise | File | Lesson | Checks |
|---|---|---|---|
| `order_size_udf` | `order_size_udf.sql` | python_udfs | `run_file` (`CREATE OR REPLACE FUNCTION WORK.ORDER_SIZE(amount NUMBER) RETURNS STRING LANGUAGE PYTHON RUNTIME_VERSION = '<supported>' HANDLER = 'size' AS $$ ... $$`: `small` under 1000, `medium` under 3000, else `large`, using `RAW_PAYMENTS.AMOUNT`); `query_value` `SELECT WORK.ORDER_SIZE(500)` = `small`; count of payments where `ORDER_SIZE(AMOUNT) = 'large'` = the number computed from `raw_payments.csv` |
| `payment_totals_proc` | `payment_totals_proc.sql` | snowpark | `run_file` (`CREATE OR REPLACE PROCEDURE WORK.BUILD_PAYMENT_TOTALS() RETURNS STRING LANGUAGE PYTHON RUNTIME_VERSION = ... PACKAGES = ('snowflake-snowpark-python') HANDLER = 'run' AS $$ ... $$` that groups `RAW.RAW_PAYMENTS` by `PAYMENT_METHOD` with the DataFrame API and saves `WORK.PAYMENT_TOTALS` with `mode="overwrite"`; then `CALL WORK.BUILD_PAYMENT_TOTALS()`); `query_value` row count = distinct payment methods in the CSV; `TOTAL` for `credit_card` = `87100` |
| `customer_ltv` | `customer_ltv.py` | snowpark | `python_script` (the script builds a Snowpark `Session` from `connection_name = os.environ.get("SNOWFLAKE_CONNECTION", "learn")`, joins `RAW_ORDERS` and `RAW_PAYMENTS`, writes `WORK.CUSTOMER_LTV` (`CUSTOMER_ID`, `LIFETIME_VALUE`) with `mode="overwrite"`, closes the session); `query_value` row count = customers with at least one payment (computed from the CSVs); `query_value` max `LIFETIME_VALUE` = the computed number |
| `push_notebook` | `push_notebook.sql` | notebooks | `run_file` (workspace live-version sequence from `stage0.sql`, `PUT file://exercises/stage10/explore_orders.ipynb` into `notebooks/` of `COURSE_WS`, `COMMIT`); `workspace_file_exists` `notebooks/explore_orders.ipynb`. The notebook ships complete (3 cells: Snowpark session via `get_active_session()`, a DataFrame over `RAW_ORDERS`, a chart); the learner only writes the push file |

- Before writing, read the docs and record: supported Python runtime versions for UDFs and procedures, whether Snowpark local `Session.builder.config("connection_name", ...)` reads `connections.toml`, how Notebooks in Workspaces run (container runtime vs warehouse; whether trials can run them without external access) and the workspace path form for a subfolder. The notebook exercise only checks the file landed; running the notebook is a manual, ungraded step in the lesson.
- Lessons cover: scalar Python UDFs, vectorized UDFs and UDTFs (lesson), packages from the Anaconda channel and the no-external-access trial limit, Snowpark DataFrames (lazy, pushed down as SQL), stored procedures vs UDFs, owner's vs caller's rights, local Snowpark vs code running in Snowflake, Notebooks in Workspaces.
- `stage10.sql`: creates the UDF and procedure (use `CREATE FUNCTION IF NOT EXISTS` and `CREATE PROCEDURE IF NOT EXISTS` if supported, otherwise report it and treat functions and procedures like views), calls the procedure, builds `CUSTOMER_LTV` with SQL; pushes the notebook last.
- [ ] **Step 1:** Add items; `uv run pytest`. Expected: FAIL.
- [ ] **Step 2:** Write content and `stage10.sql`. Build HTML.
- [ ] **Step 3:** `uv run pytest`. Expected: PASS. Commit `"Add Snowflake Stage 10: Python in Snowflake"`.

### Task 5: Snowflake Stage 8 to 10 drawings and README

Same as phase 3 Task 6: one drawing per lesson (11) plus `mask_email` (the same query seen by ACCOUNTADMIN and by LEARN_READER), `clustering` (micro-partition ranges before and after a key, with pruning) and `customer_ltv` (local Python, Snowpark DataFrame, SQL pushed down, `CUSTOMER_LTV`). Real names and numbers only. Open every PNG and fix before committing. README: stage rows for 8 to 10, the Snowpark dependency, which checks run Python locally, serverless costs in Stage 9 and how the exercises switch them off, the Enterprise features Stage 8 needs, `catch-up 10`. Commit `"Add Snowflake Stage 8-10 drawings"`.

### Task 6: Agent engine: MCP dependency and test helper

**Files:**
- Modify: `ai-agents/pyproject.toml` (add `mcp`; commit `uv.lock`), `ai-agents/tests/conftest.py`
- Test: `ai-agents/tests/engine/test_fakes.py`

**Interfaces:**
- Fixture `mcp_session(server)`: an async context manager factory that connects a `ClientSession` to a `FastMCP` server object in memory (use the SDK's in-memory transport helper; check its current name and import path in the SDK) and yields the initialized session. Fixed tests use it with `asyncio.run` or `pytest`'s async support; pick one and add `pytest-asyncio` or `anyio` only if the SDK's helper needs it.
- [ ] **Step 1:** Failing test `test_mcp_session_lists_tools_of_a_tiny_server` (a two-tool server defined in the test). Run. Expected: FAIL.
- [ ] **Step 2:** Implement. `uv run pytest`. Expected: PASS. Commit `"Add the MCP SDK and an in-memory MCP test helper"`.

### Task 7: AI agents Stage 5, MCP

**Files:**
- Create: `ai-agents/lessons/stage5/{mcp_basics,mcp_snowflake}.md` and `.html`, `exercises/stage5/{mcp_server,mcp_client,mcp_agent}.py` and `originals/`, `tests/stage5/test_*.py`, `tests/engine/solutions/stage5/*.py`, hints, `quiz/stage5.yaml`
- Modify: `ai-agents/curriculum.yaml`, `tests/engine/test_fixed_tests.py`, quiz-count tests

Stage id `stage_5_mcp`, title `Stage 5 — MCP`. Self-contained scaffolds; the Stage 4 `check_sql` and a `prepare(conn)` session guard ship ready-made inside each file that needs them.

Exercise contracts (exact):
- `mcp_server.py` defines `mcp = FastMCP("learn-snowflake")` and two tools: `run_sql(sql: str) -> dict` (blocked SQL raises `ValueError` with the guard's reason, so the client gets an error result; allowed SQL returns the Stage 2 `{"columns", "rows"}` shape, at most 50 rows) and `describe_table(table: str) -> dict`. The Snowflake connection is opened lazily once per process from `SNOWFLAKE_CONNECTION` (default `learn`) and prepared with `prepare(conn)` (`USE ROLE LEARN_READER`, `USE SECONDARY ROLES NONE`, `USE WAREHOUSE LEARN_WH`, timeout 30, query tag `learn-mcp`). A module-level `get_conn` function is the seam fixed tests replace with `fake_conn`. `if __name__ == "__main__": mcp.run()` (stdio). The scaffold ships a ready-made `list_tool_names() -> str` that connects to `mcp` in memory and returns the sorted tool names joined by `", "`. Live: `with: []` (no Claude client, no Snowflake), `call: exercises.stage5.mcp_server:list_tool_names`, `expect: {equals: "describe_table, run_sql"}`. If the engine does not accept an empty `with`, extend it in this task with a test.
- `mcp_client.call_tool(command: list[str], name: str, arguments: dict) -> dict` starts a stdio server with `StdioServerParameters(command=command[0], args=command[1:], env=os.environ copy)`, initializes a `ClientSession`, calls the tool, and returns `{"is_error": bool, "text": <joined text content>}`; `mcp_client.list_tools(command) -> list[str]`. Sync wrappers around `asyncio.run`. Fixed tests use a tiny echo server script shipped at `tests/stage5/echo_server.py`. The scaffold ships a ready-made `count_orders_via_server() -> dict` that calls the learner's `call_tool([sys.executable, "exercises/stage5/mcp_server.py"], "run_sql", {"sql": "SELECT COUNT(*) AS N FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"})`. Live: `with: []`, `call: exercises.stage5.mcp_client:count_orders_via_server`, `expect: {contains: {text: "99"}}` (the server process opens Snowflake itself, so this check needs the learner's `mcp_server` solved first; the lesson says so).
- `mcp_agent.run_agent(client, question: str, server_command: list[str] | None = None, max_turns: int = 8) -> dict` returns `{"answer", "turns", "stop"}`: lists the server's tools, converts each MCP tool to an Anthropic tool (`name`, `description`, `input_schema` from `inputSchema`), runs the Stage 3 loop, and sends every `tool_use` to `session.call_tool`; an MCP error result becomes a `tool_result` with `is_error: True`. One MCP session for the whole run. Live: `with: [client]`, `args: ["How many rows are in LEARN_SNOWFLAKE.RAW.RAW_ORDERS?"]`, `expect: {contains: {answer: "99"}, equals: {stop: end_turn}}` (the server opens Snowflake itself).
- Fixed tests: `mcp_server` tools via the Task 6 `mcp_session` fixture with `get_conn` replaced (list tools, call `run_sql` allowed and blocked, `describe_table`, `test_server_tool_error_is_an_error_result`); `mcp_client` against `echo_server.py` over real stdio; `mcp_agent` with `fake_client` and an in-memory server, asserting the tool conversion, one session, error mapping and loop rules from Stage 3.
- Lessons: what MCP is (hosts, clients, servers; tools, resources, prompts; stdio and streamable HTTP), how Claude Code and Cursor load MCP servers from config (show a config block that runs `mcp_server.py`; no secrets), the Snowflake-managed MCP server (check the docs for its current name, availability and whether it needs Cortex features) compared with the hand-built one, and safety (the server enforces the guard, not the client). Cost note for `mcp_agent`.
- [ ] **Step 1:** Add items and fixed-test cases (solutions pass, scaffolds fail). Run. Expected: FAIL.
- [ ] **Step 2:** Write content. Build HTML.
- [ ] **Step 3:** `uv run pytest`. Expected: PASS. Commit `"Add AI agents Stage 5: MCP"`.

### Task 8: AI agents Stage 5 drawings and README

One drawing per lesson (2) plus `mcp_server` (Claude host, MCP client, stdio, server, guard, Snowflake as LEARN_READER) and `mcp_agent` (MCP tools converted to Anthropic tools inside the loop). README: Stage 5 row, the `mcp` dependency, which live checks start a server process and touch Snowflake, cost of the `mcp_agent` live check, and the Stage 4 prerequisite (guard and session settings). Commit `"Add AI agents Stage 5 drawings"`.

### Task 9: Site counts

Same as phase 3 Task 10, deriving every count from the two `curriculum.yaml` files. Commit `"Update the site for Snowflake Stages 8-10 and AI agents Stage 5"`.

### Task 10: Live smoke test (manual, for the user)

Phase 1 to 3 smoke tests, plus: `catch-up 10` on a fresh trial; every Stage 8 to 10 exercise from hint 3; AI agents Stage 5 with a real key, and the MCP server added to Cursor or Claude Code by hand. Record fixes in commits naming the exercise.
