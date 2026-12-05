# Context, prompts and rules

An agent is only as good as what it knows about your project. Give it context in three ways.

![The context window holds your prompt, the AGENTS.md rules file and the files you name, and the agent has to guess anything outside it.](../../images/stage0/context_rules/context_window.png)

## 1. A clear prompt

> Bad: "fix the model"
>
> Good: "`fct_orders` double counts refunds. Add a test that fails, then fix the join in `int_payments`. Do not change other models."

## 2. A rules file

Put project conventions in `AGENTS.md` (or `.cursor/rules/`, or `CLAUDE.md`). The agent reads it every time.

```
# AGENTS.md
- Staging models: stg_<source>__<table>.sql, views only.
- Every model needs unique + not_null tests on its primary key.
- Run `dbt build --select <model>+` before saying you are done.
- Never run against the prod target.
```

## 3. Point at files

Name the exact files and models. The agent spends less time searching and guesses less.
