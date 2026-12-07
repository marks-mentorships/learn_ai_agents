# The tool use cycle

> **Before you start.** Like the rest of this stage, this lesson needs `LEARN_SNOWFLAKE.RAW.RAW_ORDERS` and the `[learn]` connection. If you did the Snowflake course you already have the table. Otherwise run `uv run ai-agents-learn setup` once from the course folder.

In the last lesson Claude picked a tool and you stopped there. An agent goes one step further: it runs the tool, hands the result back, and lets Claude answer with real data. That is one round trip, and every agent is built from them.

## Four steps

1. **You call Claude** with the question and `tools`. Leave `tool_choice` out: the default, `auto`, lets Claude decide whether it needs a tool.
2. **Claude asks.** The reply has `stop_reason == "tool_use"` and one or more `tool_use` blocks. Each has an `id`, a `name` and an `input`.
3. **You run each tool** in your own code and wrap each result in a `tool_result` block.
4. **You call Claude again** with the whole conversation so far. Claude reads the results and answers in text.

Claude never touches Snowflake. It only writes `{"sql": "SELECT COUNT(*) ..."}`. Your code decides whether to run it, which is why Stage 4 can add guardrails in one place.

## Step 1: the first call

```python
SYSTEM = (
    "You are a Snowflake analyst. Answer questions about data in Snowflake by calling the tools. "
    "Always use fully qualified table names: LEARN_SNOWFLAKE.RAW.<TABLE>, such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS. "
    "If the question names a table and needs no column names, query it with run_sql straight away. "
    "Do not call describe_table just to count rows. "
    "Answer in one short sentence that includes the numbers you found."
)

model = os.environ.get("AGENT_MODEL", "claude-haiku-5-5")
messages = [{"role": "user", "content": "How many rows are in LEARN_SNOWFLAKE.RAW.RAW_ORDERS?"}]
reply = client.messages.create(model=model, max_tokens=1024, system=SYSTEM, tools=TOOLS, messages=messages)
```

The system prompt does two jobs. It repeats the rule about fully qualified names, so the SQL runs on a connection with no current schema. And it tells Claude to query straight away when it can, because this exercise allows one round trip only.

`claude-haiku-5-5` thinks by default, and thinking tokens count toward `max_tokens` together with the reply. With `tool_choice` left at `auto` it may think before it answers, which is why these calls use `max_tokens=1024` instead of the 512 from the last lesson. If a reply still comes back with `stop_reason` set to `max_tokens`, raise `max_tokens` further.

## Steps 2 and 3: run the tools

```python
if reply.stop_reason != "tool_use":
    return "".join(b.text for b in reply.content if b.type == "text").strip()

results = []
for block in reply.content:
    if block.type != "tool_use":
        continue
    if block.name == "run_sql":
        result = run_sql(conn, block.input["sql"])
    else:
        result = describe_table(conn, block.input["table"])
    results.append({"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(result)})
```

If Claude answered without a tool, there is nothing to run: return the text.

Otherwise loop over every block. A reply can hold a text block ("I will count the rows") and several `tool_use` blocks at once, so check `block.type` and run each tool, not only the first. Each `tool_result` needs:

- `tool_use_id`: the `id` of the `tool_use` block it answers. This is how Claude matches results to calls.
- `content`: the result as text. `json.dumps(result)` turns `{"columns": ["N"], "rows": [[99]]}` into a string. This is why the tools return JSON-friendly values.

## Step 4: send the results back

```python
messages = messages + [
    {"role": "assistant", "content": reply.content},
    {"role": "user", "content": results},
]
final = client.messages.create(model=model, max_tokens=1024, system=SYSTEM, tools=TOOLS, messages=messages)
return "".join(b.text for b in final.content if b.type == "text").strip()
# "There are 99 rows in LEARN_SNOWFLAKE.RAW.RAW_ORDERS."
```

The second call sends three messages, in this order:

| Role | Content |
|---|---|
| `user` | The question |
| `assistant` | The first reply's `content`, unchanged, `tool_use` blocks included |
| `user` | One `tool_result` block per `tool_use` block, all in this one message |

![The assistant reply holds a tool_use block with id toolu_01A, the next user message holds a tool_result with the same tool_use_id and the rows [[99]], and Claude then answers that there are 99 rows with stop_reason end_turn.](../../images/stage2/tool_use_cycle/message_cycle.png)

The API is strict about this shape ([handling tool calls](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls)). The results must come straight after the assistant message that asked for them, with nothing in between. Every `tool_use` block needs its `tool_result`, even when the tool failed. In the user message, the `tool_result` blocks come first; any text you add goes after them.

Send the same `tools` and `system` on the second call. Claude may want to call another tool after seeing the results. In this exercise you stop after one round trip anyway and return whatever text came back. Stage 3 turns the round trip into a loop that keeps going until Claude is done.

## What the check costs

One round trip is two calls, and both resend the tool definitions. Say each call sends about 1,000 input tokens and gets 150 output tokens back. At the Claude Haiku 5.5 prices in the course README ($0.10 per million input tokens, $0.50 per million output tokens), two calls cost 2,000 x $0.10 / 1,000,000 = $0.0002 for input plus 300 x $0.50 / 1,000,000 = $0.00015 for output. That is about $0.00035 per live check, or close to 3,000 checks for one dollar. The `COUNT(*)` on Snowflake comes from your trial credits.

## Common pitfalls

- **Only running the first `tool_use` block.** Claude can ask for two tools at once. Every `tool_use` needs a `tool_result`, or the second call fails.
- **One user message per result.** All results go in one `user` message, as a list of blocks.
- **Forgetting the assistant message.** Without the first reply, the `tool_use_id` values point at nothing and the API rejects the call.
- **Sending a dict as `content`.** Use `json.dumps(result)`. A `Decimal` that slipped through is the usual reason `json.dumps` fails.
- **Forcing a tool here.** With `tool_choice={"type": "any"}` on the second call, Claude must call a tool again and never answers in text. Leave it out.

## Walkthrough

![In answer, call 1 asks for a tool, your code runs run_sql on Snowflake and gets the rows [[99]], call 2 sends the question, the first reply and the results back, and Claude answers with 99, with no third call; if call 1 has no tool_use you return its text.](../../images/stage2/tool_round_trip/two_calls.png)

1. Open `exercises/stage2/tool_round_trip.py`. `SYSTEM`, `TOOLS`, `run_sql` and `describe_table` are ready-made.
2. Write `answer`: the first call, run the tools, the second call, return the text. Press `v`.
3. The live check asks how many rows `RAW_ORDERS` has and expects `99` in the answer.

If the fixed tests pass but the live answer has no 99, Claude probably spent its one round trip on `describe_table` and answered without counting. Press `v` again. Stage 3 removes the one-round-trip limit.
