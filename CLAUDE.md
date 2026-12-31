@AGENTS.md

Everything below is the authoring guide: it applies only when a maintainer asks you to change the course itself, not when you help a learner.

# learn_ai_agents: authoring guide

An interactive, rustlings-style CLI course (`ai-agents-learn`) on building AI agents for data with the Anthropic Python SDK. Learners have finished [learn_snowflake](https://github.com/marks-mentorships/learn_snowflake), or run `ai-agents-learn setup` once to get the same Snowflake objects. Do not teach Python or SQL basics again.

The CLI comes from [learn_engine](https://github.com/marks-mentorships/learn_engine), a git dependency pinned to a tag. This repo holds the content, one verifier (`verifier/agent.py`) and a short `cli/main.py` with the `setup` command. Words are defined in [GLOSSARY.md](GLOSSARY.md), and the reasons behind the checks are in `docs/adr/`.

## Update the engine

1. Change the tag in `pyproject.toml`: `learn-engine @ git+https://github.com/marks-mentorships/learn_engine@v0.1.2`.
2. Run `uv lock` and `uv sync`.
3. Run the tests and lint below. Read the engine's README for changed settings.

Fix a bug in the keys, quizzes, progress or `reset` in learn_engine, never here.

## Files for one item

| What | Path |
|---|---|
| Lesson page | `lessons/stageN/<name>.md` and its built `.html`. Several exercises may share one |
| Exercise | `exercises/stageN/<id>.py`: the task in the docstring, then ready-made code and a `TODO` |
| Original | `originals/stageN/<id>.py`: byte for byte the same as the exercise. `reset` restores it |
| Reference solution | `tests/engine/solutions/stageN/<id>.py` |
| Fixed check | `tests/stageN/test_<id>.py`, named by `agent_checks.fixed` |
| Hints | `hints/stageN/<id>.md`: exactly 3 `## Hint N` sections. Hint 3 gives the code |
| Quiz | `quiz/stageN.yaml` |
| Drawings | `drawings/src/stageN/*.js`, rendered to `images/stageN/<id>/`. See `drawings/README.md` |

Every item is listed in `curriculum.yaml`. Never change an `id`: learners have it in `progress.txt`.

After writing Markdown, build the HTML: `uv run python build_lessons.py lessons/stageN/<name>.md`. Never edit `.html` by hand.

## Writing style

- Short, plain sentences. Active voice. One idea per sentence. Bold a term the first time you define it.
- Show the code or command, then say what each part does. Show real output, never invented output.
- Check every Anthropic, MCP and Snowflake claim against the current official docs, and link the page.
- No filler words, no hype, no em dashes.
- A lesson that needs Snowflake or a key says so at the top, in a `> **Before you start.**` note.

## Checks

`verifier: agent` runs two parts. The rules for `agent_checks` are in the docstring of `verifier/agent.py`.

- **Fixed check:** a pytest file with a fake client and a fake connection (`fake_client`, `fake_conn` and `mcp_session` in `tests/conftest.py`). It is free, never sees the learner's key and never opens a connection. It imports the module named by `EXERCISE_MODULE`, so the same file can check the solution.
- **Live check:** real calls, made only when every fixed test passed. They cost the learner money, so keep them few. Assert only what the checker can know: a shape, or a number that is fixed in `LEARN_SNOWFLAKE.RAW`.

Every exercise fails on its scaffold and passes with its solution. Give every assert a message that says the fix in one sentence. In Stages 5, 7 and 8, SQL that Claude wrote runs only through `check_sql` and a `LEARN_READER` session.

When you add an exercise, add it to `EXERCISES` in `tests/engine/test_fixed_tests.py`. If its live check calls a service, also add it to `NEEDS_SERVICE` in `tests/test_engine_smoke.py`. If it has no live check, add it to `FIXED_ONLY` in `tests/engine/test_curriculum_files.py`.

## Quizzes

At least 4 questions per stage: `multiple_choice` with options `a` to `d`, an `explanation`, and a `related_item` that names an item id.

- The correct option must not be the longest one.
- Spread the correct answers across a, b, c and d.
- The engine shuffles the options. In an explanation write "option b", never "(b)", "the first option" or "all of the above".

## Tests

```bash
uv run pytest -q                 # everything CI runs, offline
uv run ai-agents-learn lint      # curriculum, files and quizzes agree
```

`tests/stageN/` holds the learner's checks. They fail until the exercise is solved, so neither `uv run pytest` nor CI runs them directly.

Never run a live check, `setup` or anything else that reaches Anthropic or Snowflake from a test. Never commit `.env`.
