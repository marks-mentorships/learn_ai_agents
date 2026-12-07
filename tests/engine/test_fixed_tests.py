"""Each fixed test passes on the reference solution and fails on the scaffold.

The fixed test imports the module named by EXERCISE_MODULE, falling back to the
learner's exercise file, so the same test file checks both.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EXERCISES = [
    ("stage1", "first_call"),
    ("stage1", "system_prompt"),
    ("stage1", "structured_output"),
    ("stage2", "sql_tools"),
    ("stage2", "tool_specs"),
    ("stage2", "tool_round_trip"),
    ("stage3", "agent_loop"),
    ("stage3", "stop_conditions"),
    ("stage3", "tool_errors"),
    ("stage4", "sql_guard"),
    ("stage4", "session_guard"),
    ("stage4", "token_budget"),
    ("stage4", "human_approval"),
    ("stage5", "mcp_server"),
    ("stage5", "mcp_client"),
    ("stage5", "mcp_agent"),
    ("stage7", "eval_set"),
    ("stage7", "grade"),
    ("stage7", "run_evals"),
    ("stage8", "analyst_agent"),
    ("stage8", "analyst_eval"),
]
IDS = [f"{stage}/{exercise_id}" for stage, exercise_id in EXERCISES]


def _run_fixed(stage: str, exercise_id: str, module: str | None, extra_path: Path | None = None, select: str | None = None) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k not in ("EXERCISE_MODULE", "ANTHROPIC_API_KEY")}
    env["PYTHONPATH"] = os.pathsep.join(str(p) for p in (ROOT, extra_path) if p)
    if module:
        env["EXERCISE_MODULE"] = module
    return subprocess.run(
        [sys.executable, "-m", "pytest", f"tests/{stage}/test_{exercise_id}.py", "-v", "--no-header", "-p", "no:cacheprovider"]
        + (["-k", select] if select else []),
        capture_output=True,
        text=True,
        cwd=ROOT,
        env=env,
    )


@pytest.mark.parametrize("stage, exercise_id", EXERCISES, ids=IDS)
def test_fixed_test_passes_on_the_solution(stage, exercise_id):
    result = _run_fixed(stage, exercise_id, f"tests.engine.solutions.{stage}.{exercise_id}")
    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    assert " PASSED" in output and " FAILED" not in output, output


@pytest.mark.parametrize("system, should_pass", [
    ("You are a Snowflake analyst. Reply only with Snowflake SQL. Never wrap it in markdown fences. Do not explain.", True),
    ("You are a Snowflake analyst. Reply with SQL only. No code fences. No explanation.", True),
    ("You are a Snowflake analyst. Write SQL. Do not explain.", False),
    ("You are a Snowflake analyst. Reply only with Snowflake SQL. Do not explain.", False),
    ("You are an analyst. Reply only with SQL. No markdown. Do not explain.", False),
])
def test_system_prompt_rules_accept_reasonable_wording(tmp_path, system, should_pass):
    (tmp_path / "learner_prompt.py").write_text(f"SYSTEM = {system!r}\n")
    result = _run_fixed("stage1", "system_prompt", "learner_prompt", tmp_path, "test_system_prompt_sets_the_rules")
    output = result.stdout + result.stderr
    assert (result.returncode == 0) is should_pass, output


@pytest.mark.parametrize("stage, exercise_id", EXERCISES, ids=IDS)
def test_fixed_test_fails_on_the_scaffold(stage, exercise_id):
    result = _run_fixed(stage, exercise_id, None)
    output = result.stdout + result.stderr
    assert result.returncode == 1, output
    assert " FAILED" in output, output


@pytest.mark.parametrize("description, should_pass", [
    ("Get the column names and types of one Snowflake table. Use it before writing SQL.", True),
    ("Call this first to look up columns and types", True),
    ("Use this when you need the columns and their types.", True),
    ("Describes a table.", False),
])
def test_describe_table_description_accepts_reasonable_wording(tmp_path, description, should_pass):
    (tmp_path / "learner_tools.py").write_text(
        "from tests.engine.solutions.stage2.tool_specs import TOOLS, pick_tool\n"
        f"TOOLS[1] = dict(TOOLS[1], description={description!r})\n"
    )
    result = _run_fixed("stage2", "tool_specs", "learner_tools", tmp_path, "describe_table_description")
    output = result.stdout + result.stderr
    assert (result.returncode == 0) is should_pass, output
