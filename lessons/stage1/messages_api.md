# The Messages API

Every agent in this course is built on one call: `client.messages.create`. You send a list of messages. Claude sends back one reply. Everything else, tools and loops included, is built on top of this call.

## Set up

The course reads your key from `.env` in the course folder. Copy `.env.example` to `.env` and fill it in:

```
ANTHROPIC_API_KEY=sk-ant-...
AGENT_MODEL=claude-haiku-5-5
```

Never commit `.env`. It is already in `.gitignore`.

The checker builds the client for you and passes it to your function. In your own scripts you build it like this:

```python
import anthropic

client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
```

## One call

```python
import os

reply = client.messages.create(
    model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5"),
    max_tokens=512,
    messages=[{"role": "user", "content": "Name one Snowflake warehouse size."}],
)
print(reply.content[0].text)
```

![The request sends model claude-haiku-5-5, max_tokens 512 and a list of messages, and the reply holds a content list of blocks, a stop_reason and usage.](../../images/stage1/messages_api/request_response.png)

Three arguments are required:

- `model` is the model to use. The course reads it from `AGENT_MODEL` so you can change it in one place. The default is `claude-haiku-5-5`, which is fast and cheap.
- `max_tokens` is the most tokens Claude may write in the reply. It is a cap, not a target. If the reply hits the cap it is cut off.
- `messages` is the conversation so far. Each message has a `role` (`user` or `assistant`) and `content`.

Read the model name when the call runs, not once at the top of the file. The checker sets `AGENT_MODEL` just before it calls your function, from your `.env` or the course default. A value read when the file is imported can miss it.

## What comes back

The reply is a message object. The parts you use most:

| Field | What it holds |
|---|---|
| `content` | A list of blocks. A plain answer is one block with `type == "text"` and the words in `.text`. |
| `stop_reason` | Why Claude stopped: `end_turn` when it finished, `max_tokens` when it hit the cap, `tool_use` when it wants a tool. |
| `usage` | Input and output token counts. You pay for both. |

`content` is a list because a reply can hold more than one block. In Stage 2 a reply holds a `tool_use` block next to the text.

## System prompts

A system prompt sets the rules for the whole conversation. It goes in its own `system` argument, not in `messages`:

```python
SYSTEM = "You are a Snowflake analyst. Reply with Snowflake SQL only."

reply = client.messages.create(
    model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5"),
    max_tokens=512,
    system=SYSTEM,
    messages=[{"role": "user", "content": "Count the rows in RAW_ORDERS."}],
)
```

Write the system prompt like a rules file. Say what to do and what not to do. If you want SQL you can run, say so: no markdown fences, no explanation. Models still slip now and then, so clean the reply in code too. The exercise gives you a `strip_fences` helper for that.

## Common pitfalls

- **Putting the system prompt in `messages`.** There is no `system` role in `messages`. Use the `system` argument.
- **A tiny `max_tokens`.** The reply is cut off mid-sentence and `stop_reason` is `max_tokens`.
- **Hard-coding the model.** Read `AGENT_MODEL` so the checker and your `.env` decide.
- **Pasting the key into code.** Keep it in `.env`.

## Walkthrough

1. Open `exercises/stage1/first_call.py`. Write `ask`: one call, return the text. Press `v`.
2. Open `exercises/stage1/system_prompt.py`. Write `SYSTEM` and `ask_analyst`. Press `v`.

The checker first runs your function with a fake client, which costs nothing. Only when that passes does it make one real call to Claude.
