## Hint 1

The Stage 2 round trip, in a `for` loop:

1. Call Claude with all the messages so far.
2. Append the reply as an assistant message.
3. If `reply.stop_reason` is `"tool_use"`, run the tools, append one user message of results, and go round again.
4. Otherwise return the answer, the number of calls and `reply.stop_reason`.

If the loop runs out of turns, return `"stop": "max_turns"`.

## Hint 2

Count the turns with the loop variable, starting at 1:

```python
messages = [{"role": "user", "content": question}]
for turn in range(1, max_turns + 1):
    reply = client.messages.create(model=model, max_tokens=1024, system=SYSTEM, tools=TOOLS, messages=messages)
    messages.append({"role": "assistant", "content": reply.content})
    if reply.stop_reason != "tool_use":
        return {"answer": ..., "turns": turn, "stop": reply.stop_reason}
    ...
```

Append `reply.content` as it is. Do not keep only the `tool_use` blocks: a thinking block that came with them has to go back too.

## Hint 3

```python
def run_agent(client, conn, question: str, max_turns: int = 8) -> dict:
    model = os.environ.get("AGENT_MODEL", "claude-haiku-5-5")
    messages = [{"role": "user", "content": question}]
    text = ""
    for turn in range(1, max_turns + 1):
        reply = client.messages.create(model=model, max_tokens=1024, system=SYSTEM, tools=TOOLS, messages=messages)
        messages.append({"role": "assistant", "content": reply.content})
        text = "".join(b.text for b in reply.content if b.type == "text").strip()
        if reply.stop_reason != "tool_use":
            return {"answer": text, "turns": turn, "stop": reply.stop_reason}
        results = []
        for block in reply.content:
            if block.type != "tool_use":
                continue
            if block.name == "run_sql":
                result = run_sql(conn, block.input["sql"])
            else:
                result = describe_table(conn, block.input["table"])
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(result)})
        messages.append({"role": "user", "content": results})
    return {"answer": text, "turns": max_turns, "stop": "max_turns"}
```

If the live answer says "credit card" instead of `credit_card`, Claude reworded the value. Press `v` again.
