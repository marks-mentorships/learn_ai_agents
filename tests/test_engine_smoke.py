"""The course loads through learn_engine, and its exercises pass and fail when they should.

Runs offline in a copy of the course: no API key, no .env, no Snowflake connection.
"""

import shutil
from pathlib import Path

import pytest
from learn_engine import Course
from learn_engine.lint import lint

from cli import main
from verifier import agent
from verifier.agent import AgentVerifier

ROOT = Path(__file__).resolve().parents[1]
SOLUTIONS = ROOT / "tests" / "engine" / "solutions"

# Exercises whose live check needs a service. test_fixed_tests.py runs the fixed check of their solutions.
ANTHROPIC = "live check calls the Anthropic API"
SNOWFLAKE = "live check queries Snowflake"
BOTH = "live check calls the Anthropic API and queries Snowflake"
NEEDS_SERVICE = {
    "first_call": ANTHROPIC,
    "system_prompt": ANTHROPIC,
    "structured_output": ANTHROPIC,
    "sql_tools": SNOWFLAKE,
    "tool_specs": ANTHROPIC,
    "tool_round_trip": BOTH,
    "agent_loop": BOTH,
    "tool_errors": BOTH,
    "sql_guard": SNOWFLAKE,
    "session_guard": SNOWFLAKE,
    "token_budget": BOTH,
    "mcp_client": SNOWFLAKE,  # through the MCP server process it starts
    "mcp_agent": BOTH,
    "eval_set": SNOWFLAKE,
    "run_evals": BOTH,
    "analyst_agent": BOTH,
    "analyst_eval": BOTH,
}


def load(root: Path) -> Course:
    return Course(root, name="ai-agents-learn", verifiers={"agent": AgentVerifier})


EXERCISES = [item for item in load(ROOT).items if item.type == "exercise"]


@pytest.fixture
def course(tmp_path, monkeypatch) -> Course:
    """A copy of the course that starts from the scaffolds and cannot reach any service."""
    root = tmp_path / "course"
    root.mkdir()
    shutil.copy(ROOT / "curriculum.yaml", root)
    shutil.copytree(ROOT / "originals", root / "exercises")
    shutil.copytree(ROOT / "tests", root / "tests", ignore=shutil.ignore_patterns("__pycache__"))
    monkeypatch.setattr(agent, "ROOT", root)
    monkeypatch.setenv("HOME", str(tmp_path))
    for name in ("COURSE_ROOT", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "SNOWFLAKE_HOME", "SNOWFLAKE_CONNECTION"):
        monkeypatch.delenv(name, raising=False)
    return load(root)


def verify(course: Course, item_id: str):
    item = course.get_item(item_id)
    return course.verifiers[item.verifier]().verify(str(item.exercise_path))


def test_every_item_resolves():
    course = load(ROOT)
    assert len(course.items) == 44
    for item in course.items:
        assert item.lesson_path and item.lesson_path.is_file(), item.id
        if item.type == "exercise":
            assert item.exercise_path.is_file(), item.id
            assert item.verifier in course.verifiers, item.id
            assert len(item.hints) == 3, item.id


def test_lint_finds_no_errors():
    assert lint(ROOT, load(ROOT).verifiers).errors == []


def test_the_app_has_the_engine_and_the_course_commands():
    names = {command.name or command.callback.__name__ for command in main.app.registered_commands}
    assert {"setup", "list", "quiz", "reset", "lint", "doctor", "certificate"} <= names


@pytest.mark.parametrize("item_id", [item.id for item in EXERCISES])
def test_scaffold_fails(course, item_id):
    result = verify(course, item_id)
    assert result.syntax_ok and result.failed_tests
    assert not [t for t in result.tests if t.name.startswith("live call")]


@pytest.mark.parametrize("item_id", [
    pytest.param(item.id, marks=pytest.mark.skip(reason=NEEDS_SERVICE[item.id]) if item.id in NEEDS_SERVICE else ())
    for item in EXERCISES
])
def test_solution_passes(course, item_id):
    item = course.get_item(item_id)
    shutil.copy(SOLUTIONS / item.exercise_path.relative_to(course.root / "exercises"), item.exercise_path)
    result = verify(course, item_id)
    assert result.passed, [(t.name, t.message) for t in result.tests] or result.syntax_error
