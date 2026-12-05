## Hint 1

The whole function is two steps. Call `client.messages.create(...)` with `model`, `max_tokens` and `messages`. Then pull the text out of the reply.

Read the model inside the function with `os.environ.get("AGENT_MODEL", "claude-haiku-5-5")`. The checker sets `AGENT_MODEL` before it calls you.

## Hint 2

The reply's `content` is a list of blocks. A plain answer is one block with `type == "text"`, and the words are in `.text`.

```python
reply = client.messages.create(
    model=...,
    max_tokens=512,
    messages=[...],
)
```

`messages` is a list with one dict: the role and the content.

## Hint 3

The full function:

```python
def ask(client, question: str) -> str:
    reply = client.messages.create(
        model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5"),
        max_tokens=512,
        messages=[{"role": "user", "content": question}],
    )
    return next(block.text for block in reply.content if block.type == "text")
```

`reply.content[0].text` also works for a plain reply. The `next(...)` form keeps working when a reply holds other blocks too.
