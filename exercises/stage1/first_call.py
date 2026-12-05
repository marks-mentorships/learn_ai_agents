"""Exercise: your first Claude call.

TASK: write ask(client, question). Send `question` to Claude as one user message
and return the text of the reply.

- Make exactly one call to client.messages.create(...).
- model: os.environ.get("AGENT_MODEL", "claude-haiku-5-5"), read inside the function.
- max_tokens: 512
- messages: a list with one message, {"role": "user", "content": question}
- Return the text of the first text block in the reply.

`client` is an anthropic.Anthropic client. The checker passes in a fake client
first, then a real one. Lesson: lessons/stage1/messages_api.html
"""

import os


def ask(client, question: str) -> str:
    # TODO: call client.messages.create(...) and return the reply text
    raise NotImplementedError("Write ask(): one client.messages.create call, then return the reply text.")
