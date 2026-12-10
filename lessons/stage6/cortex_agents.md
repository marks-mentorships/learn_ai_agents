# Cortex Agents

> **Before you start.** This lesson is read-along. There is no exercise and no check, and the course never connects to Cortex Agents for you. On a trial account, Snowflake's AI features, which include Cortex Agents, stay off until you add a credit card. Adding a card does not end the trial or turn it into a paid account. Serverless features, including AI features, use your free credits. You can read this lesson without a card.

In Stages 3 to 5 you built an agent loop yourself. Your Python code called Claude, ran each tool Claude asked for and went round again. A **Cortex Agent** is the same idea, but Snowflake runs the loop. The docs call Cortex Agents "a fully managed agentic platform for building and running AI agents within Snowflake's governed environment".

## What a Cortex Agent is

A Cortex Agent is an object in a schema, like a table or a view. It holds four things:

- **A model.** `orchestration: auto` lets Snowflake choose.
- **Instructions.** Text that tells the agent how to answer and when to use each tool.
- **Tools.** What the agent can call.
- **Tool resources.** The Snowflake objects each tool works on.

When you ask it a question, the agent runs a loop of three steps. It plans how to answer, calls the tools it picked, then reflects on the results. After reflecting it asks you a clarifying question, calls another tool or writes the answer. You know this loop already. It is your `run_agent`, run by Snowflake.

![A request to POST .../agents/PAYMENTS_AGENT:run goes to the agent object PAYMENTS_AGENT, where Snowflake runs a loop of plan, call tools and reflect, then again, until it asks you a question or answers. The agent object holds model orchestration: auto, instructions, tools and tool_resources, and a budget of 30 seconds and 16000 tokens. Its tool PaymentsAnalyst is cortex_analyst_text_to_sql, which uses the semantic view PAYMENTS_SV over the LEARN_SNOWFLAKE.RAW tables; a second tool, cortex_search with a search_service, is added by name. You read the reply as a stream of events: response.text.delta, response.tool_use, response.tool_result, response and done.](../../images/stage6/cortex_agents/agent_object.png)

## The two main tools

| Tool type | What it does | What it needs |
|---|---|---|
| `cortex_analyst_text_to_sql` | Turns a question about structured data into SQL, using a semantic view | A semantic view (`semantic_view`) |
| `cortex_search` | Finds passages in unstructured text, such as policy documents | A Cortex Search service (`search_service`) |

Cortex Analyst plays the part of your `run_sql` and `describe_table` tools. A semantic view tells it what the columns mean, so it does not guess from column names. Cortex Search is a tool your hand-built agent never had.

The docs list more tools: code execution, charts, custom tools (stored procedures and UDFs), MCP connectors and web search. This lesson sticks to the two above.

## CREATE AGENT

You define an agent with SQL. The names below are made up. The course does not create a semantic view or a search service, so you cannot run this as it is:

```sql
CREATE OR REPLACE AGENT LEARN_SNOWFLAKE.RAW.PAYMENTS_AGENT
  COMMENT = 'Answers questions about orders and payments'
  FROM SPECIFICATION
  $$
  models:
    orchestration: auto
  orchestration:
    budget:
      seconds: 30
      tokens: 16000
  instructions:
    response: "Answer in one or two sentences. Quote the numbers."
    orchestration: "Use PaymentsAnalyst for questions about orders and payments."
  tools:
    - tool_spec:
        type: "cortex_analyst_text_to_sql"
        name: "PaymentsAnalyst"
        description: "Answers questions about orders and payments by writing SQL"
  tool_resources:
    PaymentsAnalyst:
      semantic_view: "LEARN_SNOWFLAKE.RAW.PAYMENTS_SV"
  $$;
```

The `tool_resources` key matches each tool by its `name`. To add document search, you add a second `tool_spec` of type `cortex_search` and give its name a `search_service` entry.

Two points from the docs. A successful `CREATE AGENT` "doesn't guarantee valid tool specifications", so test the agent before you rely on it. And you need the `CREATE AGENT` privilege on the schema.

## Agent Studio in Snowsight

You do not have to write the YAML by hand. Snowsight has a page for building agents. In the **AI & ML** menu it shows as **Agent Studio**. The docs call the same page **Agents** under **AI & ML**. Select **Create agent**, then:

- Add tools, such as Cortex Analyst, Cortex Search, custom tools or web search.
- Write the orchestration and response instructions.
- Test the agent in the playground. You type a question and refine the tools and instructions until it answers as you want.
- Open the **Configuration** tab to edit an agent later, and the **Observability** pane to see its threads.

The page and `CREATE AGENT` build the same object. The docs list three ways to build an agent: Snowsight, SQL and the REST API. To change an existing agent in SQL, use `ALTER AGENT ... MODIFY LIVE VERSION SET SPECIFICATION`. The new specification "completely replaces the existing one", so send the whole YAML, not only the part you changed.

Roles and privileges work the same on every route. A user who opens Agent Studio still needs the access described in "Access and cost" below.

## The agent run REST API

You call an agent over HTTP. For an agent object, the docs give this endpoint:

```
POST /api/v2/databases/{database}/schemas/{schema}/agents/{name}:run
```

There is also `POST /api/v2/cortex/agent:run`, which runs without an agent object. You send the model, instructions and tools in the request itself. The body has a `messages` list:

```json
{
  "messages": [
    {"role": "user", "content": [{"type": "text", "text": "Which payment method has the highest total?"}]}
  ],
  "stream": false
}
```

Two things to notice. Each message has `content` as a list of typed parts, the same shape as in Claude's Messages API. And the request needs an `Authorization` token. The docs have an Authentication section that lists the token types. This lesson does not cover them.

With `stream` on, you get server-sent events, one after another. Some are `response.text.delta` (a piece of the answer), `response.tool_use` and `response.tool_result` (a tool call and its result), `response` (the final output) and `done`. The docs say clients should handle event types they do not know.

## The same question, two ways

Question: "Which payment method has the highest total in `RAW_PAYMENTS`?"

**Hand-built (Stages 3 and 4).** You own the loop:

```python
result = run_agent(client, conn, "Which payment method has the highest total in RAW_PAYMENTS?")
print(result["answer"], result["turns"], result["stop"])
```

Inside, your code calls Claude each turn and runs `run_sql` and `describe_table` itself. It checks every query with `check_sql` and runs as `LEARN_READER`. You see every turn, the stop reason and each tool result.

**Cortex Agent.** Snowflake owns the loop. You send one request and read the stream:

```python
import os, requests

url = f"https://{os.environ['SNOWFLAKE_ACCOUNT_URL']}/api/v2/databases/LEARN_SNOWFLAKE/schemas/RAW/agents/PAYMENTS_AGENT:run"
body = {
    "messages": [{"role": "user", "content": [{"type": "text", "text": "Which payment method has the highest total in RAW_PAYMENTS?"}]}],
    "stream": False,
}
headers = {"Authorization": os.environ["SNOWFLAKE_TOKEN"], "Content-Type": "application/json", "Accept": "application/json"}
reply = requests.post(url, json=body, headers=headers, timeout=60)
print(reply.json())
```

This is read-along code. The course does not run it. The account URL and the token come from your own account, and the token type depends on how you authenticate, so check the docs before you use it.

Both versions should end with `credit_card`, and the total 87100 cents ($871), if the semantic view is right. The hand-built agent got there because you wrote the SQL guard and the loop. The Cortex Agent got there because the semantic view told Cortex Analyst what `PAYMENT_METHOD` and `AMOUNT` mean.

## Trade-offs

| | Hand-built (Stages 3 to 5) | Cortex Agent |
|---|---|---|
| **Control** | Total. You write the loop, the stop conditions, the guard and the prompts | You set instructions, tools and a budget. Snowflake runs the loop |
| **Cost** | Anthropic tokens, plus warehouse time for your queries | Orchestration tokens, Cortex Analyst tokens, Cortex Search charges and warehouse time |
| **Governance** | You build it: the `LEARN_READER` role and `check_sql` | Roles and privileges apply. A caller needs access to the agent and to every object its tools use |
| **Where the loop runs** | On your machine, calling Anthropic | Inside Snowflake |
| **Testing** | Fixed tests with a fake client, as in this course | You test the agent with real questions in your account |

Neither side is better in general. Use the hand-built agent when you need a custom loop, your own model or your own tools. Use a Cortex Agent when the data and the governance already live in Snowflake and you want them applied for you.

## Access and cost

- To call an agent, a role needs the `SNOWFLAKE.CORTEX_USER` or `SNOWFLAKE.CORTEX_AGENT_USER` database role, privileges on the agent, and privileges on the objects its tools use.
- Orchestration is billed by tokens. Cortex Analyst is billed per token. Cortex Search charges depend on index size and how long the index lasts. Custom tools use warehouse compute.
- On a trial account, none of this works until you add a credit card.

## Docs

- [Cortex Agents](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents)
- [CREATE AGENT](https://docs.snowflake.com/en/sql-reference/sql/create-agent)
- [Create and manage agents](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-manage)
- [Cortex Agents Run API](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-run)
- [Trial accounts](https://docs.snowflake.com/en/user-guide/admin-trial-account)
