"""Each Stage 1 fixed test passes on the reference solution and fails on the scaffold.

The fixed test imports the module named by EXERCISE_MODULE, falling back to the
learner's exercise file, so the same test file checks both.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EXERCISES = ["first_call", "system_prompt", "structured_output"]


def _run_fixed(exercise_id: str, module: str | None) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k not in ("EXERCISE_MODULE", "ANTHROPIC_API_KEY")}
    env["PYTHONPATH"] = str(ROOT)
    if module:
        env["EXERCISE_MODULE"] = module
    return subprocess.run(
        [sys.executable, "-m", "pytest", f"tests/stage1/test_{exercise_id}.py", "-v", "--no-header", "-p", "no:cacheprovider"],
        capture_output=True,
        text=True,
        cwd=ROOT,
        env=env,
    )


@pytest.mark.parametrize("exercise_id", EXERCISES)
def test_fixed_test_passes_on_the_solution(exercise_id):
    result = _run_fixed(exercise_id, f"tests.engine.solutions.stage1.{exercise_id}")
    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    assert " PASSED" in output and " FAILED" not in output, output


@pytest.mark.parametrize("exercise_id", EXERCISES)
def test_fixed_test_fails_on_the_scaffold(exercise_id):
    result = _run_fixed(exercise_id, None)
    output = result.stdout + result.stderr
    assert result.returncode == 1, output
    assert " FAILED" in output, output
