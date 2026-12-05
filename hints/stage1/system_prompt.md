## Hint 1

Two parts. `SYSTEM` is a plain string with the rules. `ask_analyst` is the same call as `ask` in the last exercise, plus `system=SYSTEM`.

The checker looks for four rules in `SYSTEM`: it mentions Snowflake, it says to reply with SQL only ("SQL only" or "only ... SQL" in one sentence, such as "Reply only with Snowflake SQL"), it forbids markdown fences, and it forbids explanation ("explain" or "explanation").

## Hint 2

The system prompt goes in its own argument, not in `messages`:

```python
reply = client.messages.create(
    model=...,
    max_tokens=512,
    system=SYSTEM,
    messages=[{"role": "user", "content": question}],
)
```

Claude sometimes wraps SQL in ```` ```sql ```` fences anyway. Pass the reply text through `strip_fences()` before you return it.

## Hint 3

Replace `SYSTEM` and `ask_analyst` with:

```python
SYSTEM = (
    "You are a Snowflake analyst. Reply with SQL only, written in Snowflake SQL. "
    "Use no markdown fences and add no explanation."
)


def ask_analyst(client, question: str) -> str:
    reply = client.messages.create(
        model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5"),
        max_tokens=512,
        system=SYSTEM,
        messages=[{"role": "user", "content": question}],
    )
    text = next(block.text for block in reply.content if block.type == "text")
    return strip_fences(text)
```

Keep `strip_fences` as it is.
