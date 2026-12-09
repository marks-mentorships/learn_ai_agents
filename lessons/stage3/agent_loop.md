# The agent loop

> **Before you start.** This stage queries `LEARN_SNOWFLAKE.RAW` over the `[learn]` connection. If you did the Snowflake course you already have its tables. Otherwise run `uv run ai-agents-learn setup` once from the course folder.

In Stage 2 you made one round trip: Claude asked for a tool, you ran it, Claude answered. If Claude wanted a second tool, you stopped anyway. An agent does not stop there. It keeps going round until Claude says it is done. That loop is the whole difference between a chatbot with tools and an agent.

## The loop in five lines

```python
messages = [{"role": "user", "content": question}]
for turn in range(1, max_turns + 1):
    reply = client.messages.create(model=model, max_tokens=1024, system=SYSTEM, tools=TOOLS, messages=messages)
    messages.append({"role": "assistant", "content": reply.content})
    if reply.stop_reason != "tool_use":
        return {"answer": text_of(reply), "turns": turn, "stop": reply.stop_reason}
    messages.append({"role": "user", "content": run_every_tool(reply)})
return {"answer": ..., "turns": max_turns, "stop": "max_turns"}
```

Each turn is one call to Claude. The conversation grows by two messages per turn: Claude's reply, then your tool results. Every call sends the whole conversation again, because the API keeps no memory between calls.

For "Which payment method has the highest total amount in RAW_PAYMENTS?" a run often looks like this:

| Turn | Claude does | `stop_reason` | You append |
|---|---|---|---|
| 1 | Calls `describe_table` on `RAW_PAYMENTS` | `tool_use` | The reply, then the column list |
| 2 | Calls `run_sql` with a `SUM(AMOUNT) ... GROUP BY PAYMENT_METHOD` | `tool_use` | The reply, then the totals |
| 3 | Answers: credit_card, with 87100 | `end_turn` | The reply, and you return |

Claude decides the path. Another run may skip `describe_table` and query straight away, or ask for both tools in one reply. The loop does not care: it runs whatever Claude asks for until Claude stops asking.

## The rules that keep the API happy

These come from Stage 2 and still hold on every turn ([handling tool calls](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls)):

- **Append the reply unchanged.** `{"role": "assistant", "content": reply.content}`, every block included.
- **One user message per turn.** All the `tool_result` blocks for that reply go in one message, in the order of the `tool_use` blocks, each with the `id` of the block it answers.
- **Same settings every turn.** `model`, `max_tokens=1024`, `system=SYSTEM`, `tools=TOOLS`. Leave `tool_choice` out: with a forced tool, Claude could never answer in text and the loop would only end at `max_turns`.

## Thinking blocks go back too

`claude-haiku-5-5` thinks by default, so `reply.content` can start with a `thinking` block before the text and `tool_use` blocks. When you return tool results, Claude carries on the same answer it started, and it needs its earlier reasoning to do that. The docs are firm: pass every `thinking` block back "complete and unmodified, alongside the `tool_use` block it accompanied" ([preserving thinking blocks](https://platform.claude.com/docs/en/build-with-claude/thinking#preserving-thinking-blocks), and the worked example in [thinking in tool workflows](https://platform.claude.com/docs/en/build-with-claude/thinking-tool-workflows)).

Appending `reply.content` as it is does this for free. The mistake is to rebuild the assistant message from only the `tool_use` blocks. That drops the thinking, and the next call can fail.

Thinking tokens also count toward `max_tokens`, which is why this stage uses 1024, as the Stage 2 round trip did.

## Why it stopped

`stop_reason` tells you why each reply ended ([stop reasons](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons)). The loop reads it after every call:

| `stop_reason` | Meaning | The loop |
|---|---|---|
| `tool_use` | Claude wants tools run | Run them, loop again |
| `end_turn` | Claude is done | Return, `stop: "end_turn"` |
| `max_tokens` | The reply hit `max_tokens` and was cut off | Return, `stop: "max_tokens"` |
| `refusal`, `stop_sequence` | Claude declined, or hit one of your stop sequences | Return the reason as `stop` |
| (none) | `max_turns` calls went by and Claude still wanted a tool | Return, `stop: "max_turns"` |

![After each call the loop reads stop_reason: tool_use runs every tool and goes round for the next turn, while end_turn, max_tokens and reaching max_turns each return with that stop value.](../../images/stage3/agent_loop_lesson/stop_reasons.png)

Only `tool_use` keeps going. That one rule handles every other case: whatever the reason, the loop returns it, and the caller decides what to do with an answer that ended early.

Two of these need care:

- **`max_tokens` with a `tool_use` block.** A reply cut off mid-tool-call can end in a `tool_use` block whose input is half written. Never run it. Check `stop_reason` first, then look for `tool_use` blocks.
- **`max_turns`.** The last reply asked for a tool, so it may have no text at all. In `stop_conditions` you keep the last text Claude wrote in any reply ("I will look at the columns first.") and return that, or `""` if there was none.

You will also see `pause_turn` in the docs. It only happens with server tools, the ones Anthropic runs for you, such as web search. Your tools are all client tools, so this loop never gets it.

## Count the turns

`turns` is the number of calls to Claude, not the number of tools run. A reply that asks for two tools is still one turn. `max_turns` caps the calls, and with them the cost: each turn resends the whole conversation, so a loop that never ends would never stop costing money. Stage 4 adds more guardrails; the turn limit is the first.

## What the check costs

The live check for `agent_loop` usually takes 3 to 5 calls, and each call resends a longer conversation. Say 4 calls with about 6,000 input tokens between them, and 300 output tokens each (thinking included), so 1,200 output tokens. At the Claude Haiku 5.5 prices in the course README ($0.10 per million input tokens, $0.50 per million output tokens), that is 6,000 x $0.10 / 1,000,000 = $0.0006 for input plus 1,200 x $0.50 / 1,000,000 = $0.0006 for output: about $0.0012 per live check, or roughly 800 checks for one dollar. `stop_conditions` has no live check, so it costs nothing.

## Common pitfalls

- **Rebuilding the assistant message.** Send `reply.content`, not a list you built from the `tool_use` blocks.
- **Counting tools as turns.** `turns` goes up once per `client.messages.create` call.
- **Treating `max_tokens` like `tool_use`.** Only `tool_use` means the tool calls are complete.
- **A `while True` loop.** Without `max_turns`, a model that keeps asking for tools keeps you paying. Use `for turn in range(1, max_turns + 1)`.
- **Resetting `messages` each turn.** The list must grow. If each call sends only the question, Claude starts over every time.

## Walkthrough

1. Open `exercises/stage3/agent_loop.py`. `SYSTEM`, `TOOLS`, `run_sql` and `describe_table` are ready-made. Write `run_agent`. Press `v`.
2. The live check asks which payment method has the highest total in `RAW_PAYMENTS`. It expects `credit_card` in the answer and `stop` equal to `end_turn`. If the answer says "credit card" without the underscore, Claude reworded the value: press `v` again.
3. Open `exercises/stage3/stop_conditions.py`. The same loop, but now `stop` must say exactly why it ended, and `max_turns` returns the last text seen. Fixed tests only.
