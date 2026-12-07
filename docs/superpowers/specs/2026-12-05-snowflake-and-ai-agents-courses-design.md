# Snowflake and AI Agents full courses: design

> The two courses now live in separate repos, `learn_ai_agents` (this one) and `learn_snowflake`, split from learn-data on 2026-12-07.
> learn-data is deprecated, so `ai-agents/...` paths in this document mean this repo's root.

Agreed in a grilling session on 2026-12-05. Vocabulary is in `GLOSSARY.md`; the two surprising choices are recorded in `docs/adr/0001` and `docs/adr/0002`.

## Decisions

1. Remove the `dbt-snowflake` demo course completely. Its ideas (auth and roles for dbt, warehouse per model, CI with zero-copy clone) move into Snowflake Stage 7.
2. Upgrade `snowflake/` and `ai-agents/` from demo courses to full courses. Folders and ids stay the same.
3. Learning order on the site: terminal, dbt, airflow, snowflake, ai-agents. The AI agents course needs the Snowflake course's account and data.
4. The Snowflake checker runs against the learner's own Snowflake trial account (ADR 0001). Credentials live in `~/.snowflake/connections.toml` under a connection named `learn`.
5. The AI agents course teaches building an agent with the plain Anthropic Python SDK (hand-written tool loop), plus the official `mcp` SDK in the MCP stage. Using coding agents is lessons only.
6. Agent exercises pass on a fixed check plus a live check (ADR 0002). The learner's `ANTHROPIC_API_KEY` lives in the course's gitignored `.env`. Live checks use `claude-haiku-5-5`, the model the lesson chat already uses.
7. Both courses run on the learner's machine with uv. No Docker.
8. One checker class per type, with per-exercise rules in `curriculum.yaml`: `verifier: snowflake` with `snowflake_checks`, `verifier: agent` with `agent_checks`.
9. Snowflake exercises are real `.sql` or `.py` files the learner edits, with copies in `originals/` for reset. Python only where Python is the natural tool.
10. Course hygiene: Stage 0 creates `LEARN_SNOWFLAKE` (schema `WORK`), warehouse `LEARN_WH` (XSMALL, 60 s auto-suspend), role `LEARN_ROLE` and resource monitor `LEARN_MONITOR` (10 credits). All exercises work inside them. `reset` drops the database and the course warehouses.
11. Catch-up scripts: `snowflake/setup/catch_up/stageN.sql` rebuilds everything the course expects by the end of stage N, for a learner whose trial expired.
12. Data: the dbt course's `raw_customers`, `raw_orders`, `raw_payments` CSVs, loaded by the learner in Stage 3. `SNOWFLAKE_SAMPLE_DATA.TPCH_SF1` for performance work.
13. Sign-up: Enterprise edition on AWS. Add a card before Stage 13 (trials only allow AI features with a card). Openflow and hybrid tables are skipped. Items that need a card carry a `needs card` tag on the site. Amended 2026-12-07: the user chose that anything needing a card is taught as an introduction only, with lessons and no hands-on exercises or checks. That covers Snowflake Stage 13 (Cortex AI) and AI agents Stage 6 (Cortex Agents, Snowflake Intelligence), and the learner never has to add a card.
14. The course workspace `LEARN_SNOWFLAKE.WORK.COURSE_WS` is created in Stage 0 and reused in Stages 7, 10 and 11. Learners may edit locally and push with `PUT`, or edit in Snowsight; the checker reads only the workspace. Reset restores only the local copy.
15. Dashboards: Stage 11 teaches Snowflake Dashboards (`.dash` files, public preview) and Streamlit in Snowflake on the same dbt marts. The `.dash` scaffold follows Snowflake-Labs `revenue_pulse.dash` (`spec_version: 2`, `spec_revision: 5`). Publishing and sharing the artifact is a manual, ungraded step.
16. Snowflake's own AI split: Cortex AI SQL functions, Cortex Search and semantic views with Cortex Analyst in Snowflake Stage 13; Cortex Agents and Snowflake Intelligence in a new AI agents stage; Cortex Code in AI agents Stage 0 lessons.
17. Drawings in the draw-like-me style for every lesson and key exercises, at `images/stageN/<item_id>/`, rendered by a per-course copy of `dbt/drawings/render.mjs`. The site hero in `assets/draw.py` is redrawn with five courses.
18. Lessons are written in Markdown and built with a copy of `terminal/build_lessons.py`, which adds a `<title>` (the lesson chat uses it) and the chat include.
19. No icons or emoji anywhere in the new CLIs. No `COURSE_EMOJI`.
20. Copy dbt's `quiz/loader.py` (Airflow's silently skips stage quizzes).
21. Build in phases. Phase 1: remove dbt-snowflake, both checkers, Stages 0 and 1 of both courses with drawings, root registration. Later stages only after phase 1 passes a live smoke test. Amended 2026-12-05: the user chose to build phase 2 (Snowflake Stages 2 to 4, AI agents Stages 2 and 3) before the phase 1 smoke test; both are smoke-tested together. Amended again 2026-12-05: the user chose to build phase 3 (Snowflake Stages 5 to 7, AI agents Stage 4) before any smoke test; all three phases are smoke-tested together. Amended 2026-12-06: phase 4 (Snowflake Stages 8 to 10, AI agents Stage 5) is also built before any smoke test, and AI agents Stages 5 and 6 are swapped so Cortex Agents follows Snowflake Stage 13 (Cortex AI) in phase 5. Amended 2026-12-07: phase 5, the last phase (Snowflake Stages 11 to 14, AI agents Stages 6 to 8), is built as one phase before any smoke test; all five phases are smoke-tested together afterwards.
22. Phase 4 findings from the docs, 2026-12-06. Data metric functions are not supported on trial accounts, so Stage 8 teaches them in a lesson only, with no exercise. `snowflake-snowpark-python` requires `snowflake-connector-python<5`, and the course venv pins 5.x, so Snowpark scripts carry PEP 723 inline metadata and run with `uv run --script` (checker rule `python_script` with `isolated: true`). The `mcp` SDK 2.x renamed `FastMCP` to `MCPServer`; AI agents Stage 5 uses `MCPServer`, and its tools raise `ToolError` so the message reaches the client. Running a notebook in Workspaces needs the container runtime, which trials may not offer, so Stage 10 grades only the notebook upload.
23. Phase 5 findings from the docs, 2026-12-07. Since the 2026_06 behavior change bundle, `CREATE STREAMLIT` without `RUNTIME_NAME` creates a container-runtime app, which needs a compute pool that trials do not have, so Stage 11 sets `RUNTIME_NAME = 'SYSTEM$WAREHOUSE_RUNTIME'`, ships an `environment.yml` and no `pyproject.toml`. Snowflake Dashboards are available to all accounts and can be built by hand without Cortex Code; a `.dash` file is JSON whose top-level `datasources` maps an id to `{type: sql, columns, sql}` and whose tiles list datasource ids. `dash_valid` downloads the file from the workspace with `GET` and runs each datasource's SQL. Stage 11 reads the Stage 7 `DBT_PROD` marts. Iceberg tables with `EXTERNAL_VOLUME = SNOWFLAKE_MANAGED` need no bucket and work on AWS and Azure trials, so the Stage 12 exercise is a Snowflake-managed Iceberg table. AI agents Stages 7 and 8 ask questions about `LEARN_SNOWFLAKE.RAW` only, because `LEARN_READER` has no grants on the dbt schemas; the agent checker gains an `at_least` expectation for pass counts.

## Snowflake course outline (about 40 exercises)

| Stage | Title | Covers |
|---|---|---|
| 0 | Orientation | what Snowflake is, architecture, sign-up, connecting with `connections.toml` and `snow`, Workspaces and the course workspace |
| 1 | Compute and cost | warehouse sizes, auto-suspend, multi-cluster, resource monitors, statement timeouts, query history |
| 2 | Access control | roles, grants, hierarchy, future grants, least privilege, service user with key-pair auth |
| 3 | Loading data | stages, file formats, `PUT`, `COPY INTO` with error logging, schema detection; Snowpipe lesson |
| 4 | Snowflake SQL | `VARIANT`, `FLATTEN`, `QUALIFY`, JSON |
| 5 | Data protection | Time Travel, `UNDROP`, zero-copy clone, Fail-safe |
| 6 | Pipelines inside Snowflake | streams, tasks, task graphs, dynamic tables (incl. SCD Type 2) |
| 7 | dbt on Snowflake | `dbt-snowflake` locally with key-pair auth, warehouse per model, transient/dynamic table/incremental merge, CI on a clone; then dbt Projects on Snowflake: `CREATE DBT PROJECT`, `EXECUTE DBT PROJECT`, schedule with a task |
| 8 | Governance | masking and row access policies, tags, classification, data metric functions (lesson only: not on trials), access history |
| 9 | Performance | query profile, caching, clustering, search optimization, query acceleration |
| 10 | Python in Snowflake | Snowpark, UDFs, stored procedures, Notebooks in Workspaces |
| 11 | Dashboards | Snowflake Dashboards (`.dash`), Streamlit in Snowflake, when to use which |
| 12 | Sharing and open formats | secure sharing, Marketplace, Iceberg tables (lessons plus one exercise) |
| 13 | Cortex AI | `AI_COMPLETE`, `AI_CLASSIFY`, `AI_EXTRACT`, Cortex Search, semantic views, Cortex Analyst (needs card, so lessons only) |
| 14 | Snowflake as code | Git-synced workspaces, `snow` deploys, DCM Projects (lessons only) |

## AI agents course outline (about 24 exercises)

| Stage | Title | Covers |
|---|---|---|
| 0 | Working with coding agents | lessons only: what an agent is, context and rules, tools and MCP, building a dbt model with an agent, checking output, safety, Cortex Code |
| 1 | First model call | Messages API, system prompts, structured output via a forced tool |
| 2 | Tools | tool schemas, the tool-use cycle, `run_sql` and `describe_table` on Snowflake |
| 3 | The agent loop | multi-step runs, stop conditions, turn limit, error recovery |
| 4 | Guardrails | read-only role, SQL allowlist, cost limits, human approval |
| 5 | MCP | the Snowflake tools as an MCP server, called from a client |
| 6 | Cortex Agents | calling Snowflake's managed agents, compared with the hand-built one; Snowflake Intelligence lesson (after Snowflake Stage 13; needs card, so lessons only) |
| 7 | Evals | a question set graded against answers computed with SQL |
| 8 | Capstone | a data analyst agent end to end |

## Checker designs

`snowflake` checker: connect with `connection_name` from `SNOWFLAKE_CONNECTION` (default `learn`), optionally run the exercise file, then run each rule. Rule types for phase 1: `connection_ok`, `run_file`, `object_exists`, `object_property`, `query_value`, `last_result`, `workspace_file_exists`. Later stages add rules such as `grant_exists`, `dbt_project_exists`, `task_history`, `streamlit_exists`, `dash_valid`.

`agent` checker: `agent_checks.fixed` names a pytest file run against the learner's module with a fake client; `agent_checks.live` lists calls to make with a real client, each with one expectation. Phase 1 expectations: `non_empty`, `startswith`, `keys`, `equals`.

## Out of scope

Snowflake Openflow, hybrid tables, Snowpark Container Services, Native Apps, Snowflake Postgres, data clean rooms. A Spark merge into this repo.
