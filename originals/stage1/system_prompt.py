"""Exercise: a system prompt that makes Claude reply with SQL.

TASK 1: write SYSTEM, the system prompt. It must tell Claude to:
- act as a Snowflake analyst,
- reply with SQL only, in Snowflake SQL,
- use no markdown fences,
- add no explanation.

TASK 2: write ask_analyst(client, question).
- Make exactly one call to client.messages.create(...).
- model: os.environ.get("AGENT_MODEL", "claude-haiku-5-5"), read inside the function.
- max_tokens: 512
- system: SYSTEM
- messages: a list with one message, {"role": "user", "content": question}
- Return the reply text passed through strip_fences(), so the result is plain SQL.

strip_fences() is already written for you. Lesson: lessons/stage1/messages_api.html
"""

import os

# TODO: write the system prompt
SYSTEM = ""


def strip_fences(text: str) -> str:
    """Remove surrounding whitespace and any ``` fence lines from a reply."""
    lines = [line for line in text.strip().splitlines() if not line.strip().startswith("```")]
    return "\n".join(lines).strip()


def ask_analyst(client, question: str) -> str:
    # TODO: call client.messages.create(...) with system=SYSTEM and return the cleaned text
    raise NotImplementedError("Write ask_analyst(): one call with system=SYSTEM, then return strip_fences(text).")
