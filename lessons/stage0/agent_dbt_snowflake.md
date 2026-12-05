# Build a dbt model with an agent

A worked flow for adding a new mart on Snowflake with an agent.

1. **Explore.** "Using the dbt MCP, list the staging models for Stripe and show their columns."
2. **Plan.** "Propose `fct_daily_revenue`: grain, sources, tests. Do not write code yet."
3. **Build.** "Write the model and its YAML with tests. Run `dbt build --select fct_daily_revenue` on dev."
4. **Check.** "Query the result in Snowflake and compare the total for last month with `stg_stripe__charges`."

Each step is small and has an output you can read. If a step goes wrong, you fix one step, not the whole thing.
