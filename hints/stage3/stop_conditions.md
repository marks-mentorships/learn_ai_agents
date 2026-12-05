## Hint 1

Start from your `agent_loop` solution. Two things change:

- `"tool_use"` is the only stop reason that keeps the loop going. Everything else, `"max_tokens"` included, returns straight away with `reply.stop_reason` as `"stop"`.
- At `max_turns`, the answer is the last text Claude wrote in any reply, so keep it in a variable as you go.

## Hint 2

A reply with `stop_reason` `"tool_use"` can still hold a text block, such as "I will look at the columns first." Save it before you run the tools:

```python
last_text = ""
for turn in range(1, max_turns + 1):
    reply = ...
    text = "".join(b.text for b in reply.content if b.type == "text").strip()
    if reply.stop_reason != "tool_use":
        return {"answer": text, "turns": turn, "stop": reply.stop_reason}
    if text:
        last_text = text
    ...
return {"answer": last_text, "turns": max_turns, "stop": "max_turns"}
```

Check `stop_reason` before you look for `tool_use` blocks. A reply cut off by `max_tokens` can end in a `tool_use` block with half its input.

## Hint 3

```python
def run_agent(client, conn, question: str, max_turns: int = 8) -> dict:
    model = os.environ.get("AGENT_MODEL", "claude-haiku-5-5")
    messages = [{"role": "user", "content": question}]
    last_text = ""
    for turn in range(1, max_turns + 1):
        reply = client.messages.create(model=model, max_tokens=1024, system=SYSTEM, tools=TOOLS, messages=messages)
        messages.append({"role": "assistant", "content": reply.content})
        text = "".join(b.text for b in reply.content if b.type == "text").strip()
        if reply.stop_reason != "tool_use":
            return {"answer": text, "turns": turn, "stop": reply.stop_reason}
        if text:
            last_text = text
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
    return {"answer": last_text, "turns": max_turns, "stop": "max_turns"}
```
