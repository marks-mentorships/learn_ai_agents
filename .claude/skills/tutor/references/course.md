# Course card: Learn AI Agents

Building AI agents for data with the Anthropic Python SDK, for learners who know Python and SQL. The learner writes one function per `.py` file. The course checks it in two parts: a free fixed check with a fake client, then live calls paid from the learner's Anthropic key and Snowflake account.

- **Command:** `ai-agents-learn`, installed by `uv sync`. From your shell, run it as `uv run ai-agents-learn`. If `.venv` is missing, the learner has not installed the course yet: send them to "Setup" in `README.md`, and run no `uv run` command, because it would install the course itself.
- **Stages and place:** `uv run ai-agents-learn list`. `>>` marks the item the course is on. Its id is the first line of `progress.txt` after the warning (no file yet: the first item).
- **Files of an item:** exercise `exercises/stageN/<id>.py`, with the task in the docstring at the top. Hints `hints/stageN/<id>.md`. Lesson pages `lessons/stageN/*.md` (not the `.html`); the docstring names the lesson of the exercise.
- **Check:** `uv run pytest tests/stageN/test_<id>.py -q`. This is the fixed check: free, no key, no Snowflake, and it works for any exercise, not only the item the course is on. Run the file, never open it. It does not save a pass.
- **Never spend the learner's money:** do not run `uv run ai-agents-learn verify` or `setup`, and call none of their functions with a real client or connection. Once the fixed check passes, the learner presses `v` in the course tab: that makes the live calls and saves the pass. Ask them to paste what `v` printed.
- **See what the function returned:** the `OUTPUT:` lines that the fixed check prints for a failing test. The learner gets the same lines with `v`.
- **Must be running:** nothing for the fixed check. The live check needs the learner's key in `.env` and, for most exercises from Stage 2 on, their Snowflake connection `learn`: the table under "How exercises work" in `README.md` says which.
- **Move to another item:** the learner types `uv run ai-agents-learn --go <number from list>` in the course tab. Do not run it yourself: it opens the course screen. A jump is safe up to Stage 4. Stages 5, 7 and 8 build on Stage 4, `mcp_client` and `mcp_agent` start the learner's `mcp_server.py`, and Stage 8 uses the Stage 7 runner: go in order there.
- **Skill map:** the 9 stages from `list`, one line each. Stages 0 and 6 have lessons only: level them by questions. Stage 8 is the capstone and joins Stages 1 to 7.
- **Closed, never open:** `tests/` (the solutions are in `tests/engine/solutions/`), `docs/superpowers/`, `curriculum.yaml`, the `answer` and `explanation` lines in `quiz/`, and the learner's secrets: `.env` and `~/.snowflake/connections.toml`.
- **Your eyes only, never show or reword:** `hints/` (Hint 3 is the solution) and the quiz prompts. Read prompts only with `grep "prompt:" quiz/stageN.yaml`, and change the details when you use one.
- **Open:** `README.md`, `GLOSSARY.md`, `lessons/`, `exercises/`, `originals/` (the untouched exercise files), `data/` (the three tables as CSV).
