# Agent exercises are checked with a fixed part and a live Claude call

Each AI agents exercise passes only when two parts pass: a fixed check that calls the learner's code with a fake model client and prepared tool calls, and a live check that makes one real call to a small Claude model with the learner's own Anthropic API key. Recording or faking the model alone would make checks free and deterministic but would never prove the learner's code works against the real API; calling the model alone would make checks flaky and costly. The live check only asserts on things the checker can compute itself (which tool was called, a number it queried with SQL), never on the model's wording.

## Consequences

- Live checks need `ANTHROPIC_API_KEY` in the course's `.env`, so they cannot run in CI. The fixed part and the engine are unit tested.
- Exercise functions take the model client as a parameter so the fixed check can pass a fake one.
