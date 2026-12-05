## Hint 1

The function has three parts:

1. Call Claude with the question, `system=SYSTEM` and `tools=TOOLS`.
2. If `reply.stop_reason` is `"tool_use"`, run each `tool_use` block yourself with `run_sql` or `describe_table`.
3. Call Claude again with the question, the first reply and the results, and return the text.

If the first reply is plain text, return its text and skip the rest.

## Hint 2

One `tool_result` block per `tool_use` block, all in a list:

```python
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

The second call's `messages`:

```python
[
    {"role": "user", "content": question},
    {"role": "assistant", "content": reply.content},
    {"role": "user", "content": results},
]
```

## Hint 3

```python
def answer(client, conn, question: str) -> str:
    model = os.environ.get("AGENT_MODEL", "claude-haiku-5-5")
    messages = [{"role": "user", "content": question}]
    reply = client.messages.create(model=model, max_tokens=1024, system=SYSTEM, tools=TOOLS, messages=messages)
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
    messages = messages + [
        {"role": "assistant", "content": reply.content},
        {"role": "user", "content": results},
    ]
    final = client.messages.create(model=model, max_tokens=1024, system=SYSTEM, tools=TOOLS, messages=messages)
    return "".join(b.text for b in final.content if b.type == "text").strip()
```

If the live check answer has no 99 in it, Claude may have called `describe_table` first and used up the one round trip. Run the check again. Stage 3 turns this into a loop that keeps going.
