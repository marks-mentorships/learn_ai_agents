"""LocalVerifier — syntax check + pytest, run in-process on the host.

For pure-Python exercises that need no external service.
"""

import ast
import os
import subprocess
import sys
from pathlib import Path

import yaml

from .base import BaseVerifier, TestResult, VerifyResult

ROOT = Path(os.environ.get("COURSE_ROOT", Path(__file__).parent.parent))
CURRICULUM_PATH = ROOT / "curriculum.yaml"
MAX_MESSAGE = 200


def _find_test_relative(exercise_path: str) -> str | None:
    exercise = Path(exercise_path).resolve()
    with open(CURRICULUM_PATH) as f:
        curriculum = yaml.safe_load(f)
    for stage in curriculum.get("stages", []):
        for item in stage.get("items", []):
            if item.get("type") != "exercise":
                continue
            if (ROOT / item["exercise"]).resolve() == exercise:
                return item.get("test")
    return None


def _check_syntax(exercise_path: str) -> tuple[bool, str]:
    try:
        ast.parse(Path(exercise_path).read_text())
        return True, ""
    except SyntaxError as e:
        return False, f"SyntaxError on line {e.lineno}: {e.msg}"
    except (OSError, UnicodeDecodeError, ValueError) as e:
        return False, f"Could not read {exercise_path}: {type(e).__name__}: {e}"


def _run_pytest(test_relative: str, env: dict | None = None) -> tuple[list[TestResult], str | None]:
    return _parse_pytest_output(_run_pytest_raw(test_relative, env))


def _run_pytest_raw(test_relative: str, env: dict | None = None) -> str:
    """Run pytest on a file under the course root and return its combined output.

    `env` replaces os.environ as the base environment; PYTHONPATH is always set to the course root.
    """
    test_path = str(ROOT / test_relative)
    env = {**(os.environ if env is None else env), "PYTHONPATH": str(ROOT)}
    result = subprocess.run(
        [sys.executable, "-m", "pytest", test_path,
         "-v", "--tb=short", "--no-header", "--capture=no"],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
        env=env,
    )
    return result.stdout + result.stderr


def _short(text: str) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= MAX_MESSAGE else text[: MAX_MESSAGE - 3] + "..."


def _failure_messages(output: str) -> dict[str, str]:
    """Map each test in pytest's FAILURES section to the first `E   ` line of its traceback.

    Section headers look like `____ test_name ____`; a pytest.fail() message loses its `Failed: ` prefix.
    """
    messages: dict[str, str] = {}
    current = None
    in_failures = False
    for line in output.splitlines():
        if line.startswith("=") and "FAILURES" in line:
            in_failures = True
        elif line.startswith("=") and in_failures:
            break
        elif in_failures and line.startswith("_") and line.endswith("_") and line.strip("_ "):
            current = line.strip("_ ")
        elif in_failures and current and current not in messages and line.startswith("E   "):
            text = line[4:].strip()
            messages[current] = _short(text.removeprefix("Failed: "))
    return messages


def _collection_error(output: str) -> str:
    """Pull the exception out of pytest output when no test could be collected."""
    lines = output.splitlines()
    for line in lines:
        if line.startswith("ERROR ") and " - " in line:
            return _short(line[len("ERROR "):])
    errors = [ln[1:].strip() for ln in lines if ln.startswith("E ")]
    return _short(" ".join(errors[-3:])) if errors else ""


def _parse_pytest_output(output: str) -> tuple[list[TestResult], str | None]:
    results = []
    output_lines = []
    last_test_name = None
    messages = _failure_messages(output)

    def failed(name: str) -> TestResult:
        return TestResult(name=name, passed=False, message=messages.get(name, ""))

    for line in output.splitlines():
        if "OUTPUT:" in line:
            output_lines.append(line[line.index("OUTPUT:") + len("OUTPUT:"):].strip())
        if "::" in line:
            name = line.split("::")[1].split(" ")[0]
            last_test_name = name
            if " PASSED" in line:
                results.append(TestResult(name=name, passed=True))
                last_test_name = None
            elif " FAILED" in line:
                results.append(failed(name))
                last_test_name = None
            elif " ERROR" in line:
                results.append(TestResult(name=name, passed=False, message="collection error"))
                last_test_name = None
        elif line.strip() == "PASSED" and last_test_name:
            results.append(TestResult(name=last_test_name, passed=True))
            last_test_name = None
        elif line.strip() == "FAILED" and last_test_name:
            results.append(failed(last_test_name))
            last_test_name = None
    extra = "\n".join(output_lines) if output_lines else None
    return results, extra


class LocalVerifier(BaseVerifier):
    """Syntax check + pytest run in-process."""

    def verify(self, exercise_path: str) -> VerifyResult:
        syntax_ok, syntax_error = _check_syntax(exercise_path)
        if not syntax_ok:
            return VerifyResult(exercise_path=exercise_path, syntax_ok=False, syntax_error=syntax_error)

        test_relative = _find_test_relative(exercise_path)
        if test_relative is None:
            return VerifyResult(
                exercise_path=exercise_path,
                syntax_ok=True,
                syntax_error="No test file found for this exercise in curriculum.yaml",
            )

        output = _run_pytest_raw(test_relative)
        tests, extra = _parse_pytest_output(output)
        if not tests:
            detail = _collection_error(output)
            message = f"pytest collected no tests from {test_relative}" + (
                f": {detail}" if detail else " (import or syntax error?)"
            )
            tests = [TestResult("tests", False, message)]
        return VerifyResult(exercise_path=exercise_path, syntax_ok=True, tests=tests, extra=extra)
