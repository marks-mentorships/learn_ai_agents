# The Snowflake checker grades against the learner's own trial account

The Snowflake course checks every exercise by connecting to the learner's own Snowflake trial account and inspecting the objects they created, instead of running against a local emulator such as fakesnow. An emulator would keep the course free, offline and testable in CI, the way the dbt course runs on DuckDB, but it has no real warehouses, credits, roles, Time Travel, Workspaces, dbt Projects on Snowflake, dashboards or Cortex, which are most of what the course teaches.

## Consequences

- The checkers cannot run in CI: there are no shared credentials. Engine code is unit tested against a fake connection; exercises are smoke tested by hand on a real trial.
- The trial lasts 30 days or $400 of credits. Each stage ships a catch-up script that rebuilds the course objects in a fresh trial, which also makes `reset` reliable.
- Learners must pick Enterprise edition at sign-up (masking policies, row access policies, multi-cluster warehouses) and add a card before the Cortex stage.
