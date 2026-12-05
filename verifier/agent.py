"""AgentVerifier: a fixed pytest check plus live calls to the real Claude API.

Reads `agent_checks` from the matching curriculum.yaml item:

    - id: first_call
      type: exercise
      verifier: agent
      agent_checks:
        fixed: tests/stage1/test_first_call.py
        live:
          - call: "exercises.stage1.first_call:ask"
            args: ["What is 2 + 2?"]
            expect: {non_empty: true}

The fixed part runs the pytest file against the learner's module with a fake
client. The live part runs only when the fixed part passed with at least one
test: it imports the learner's module fresh, calls `func(client, *args)` with a
real client, and checks the result against one expectation. See ADR 0002.
"""

from __future__ import annotations

import contextlib
import importlib
import os
import sys
from pathlib import Path
from typing import Any, Callable

import yaml

from . import local
from .base import BaseVerifier, TestResult, VerifyResult

DEFAULT_MODEL = "claude-haiku-5-5"
LIVE_NAME = "live call"
MAX_MESSAGE = 200


@contextlib.contextmanager
def _default_model_env():
    """Set AGENT_MODEL to the course default unless the learner already set it."""
    was_set = "AGENT_MODEL" in os.environ
    os.environ.setdefault("AGENT_MODEL", DEFAULT_MODEL)
    try:
        yield
    finally:
        if not was_set:
            os.environ.pop("AGENT_MODEL", None)


def _find_agent_checks(exercise_path: str) -> dict | None:
    exercise = Path(exercise_path).resolve()
    with open(local.CURRICULUM_PATH) as f:
        curriculum = yaml.safe_load(f)
    for stage in curriculum.get("stages", []):
        for item in stage.get("items", []):
            if item.get("type") != "exercise" or not item.get("exercise"):
                continue
            if (local.ROOT / item["exercise"]).resolve() == exercise:
                return item.get("agent_checks") or {}
    return None


def _short(text: str) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= MAX_MESSAGE else text[: MAX_MESSAGE - 3] + "..."


def _describe_error(error: BaseException) -> str:
    message = f"{type(error).__name__}: {error}"
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        message = message.replace(key, "[key hidden]")
    return _short(message)


def _collection_error(output: str) -> str:
    """Pull the exception out of pytest output when no test could be collected."""
    lines = output.splitlines()
    for line in lines:
        if line.startswith("ERROR ") and " - " in line:
            return _short(line[len("ERROR "):])
    errors = [ln[1:].strip() for ln in lines if ln.startswith("E ")]
    return _short(" ".join(errors[-3:])) if errors else ""


def _fold(text: str) -> str:
    return text.strip().casefold()


def _same(actual: Any, wanted: Any) -> bool:
    """Strings compare case-insensitively after strip; anything else compares with ==."""
    if isinstance(wanted, str):
        return isinstance(actual, str) and _fold(actual) == _fold(wanted)
    return actual == wanted


def _check_expectation(result: Any, expect: dict) -> tuple[bool, str]:
    """Return (passed, message). All keys in `expect` must hold.

    `startswith` and string values in `equals` ignore case and surrounding whitespace,
    so `SELECT` matches `select`. `keys` and `non_empty` are exact.
    """
    if not isinstance(expect, dict) or not expect:
        return False, "no expectation given for this live call"
    for key, wanted in expect.items():
        if key == "non_empty":
            if isinstance(result, str):
                ok = bool(result.strip())
            elif isinstance(result, (list, tuple, set, frozenset, dict)):
                ok = len(result) > 0
            else:
                ok = False
            if wanted and not ok:
                return False, f"expected a non-empty result, got {_short(repr(result))}"
        elif key == "startswith":
            if not isinstance(result, str) or not _fold(result).startswith(_fold(str(wanted))):
                return False, f"expected text starting with {wanted!r}, got {_short(repr(result))}"
        elif key == "keys":
            if not isinstance(result, dict):
                return False, f"expected a dict, got {type(result).__name__}"
            missing = [k for k in wanted if k not in result]
            if missing:
                return False, f"missing keys {missing}, got keys {sorted(map(str, result))}"
        elif key == "equals":
            if not isinstance(result, dict):
                return False, f"expected a dict, got {type(result).__name__}"
            wrong = {k: result.get(k, "<missing>") for k, v in wanted.items() if k not in result or not _same(result[k], v)}
            if wrong:
                return False, f"expected {_short(repr(wanted))}, got {_short(repr(wrong))} for the differing keys"
        else:
            return False, f"unknown expectation {key!r}"
    return True, ""


def _fresh_import(module_name: str):
    """Import `module_name` from the course root, dropping any cached copy first."""
    root = str(local.ROOT)
    top = module_name.split(".")[0]
    for name in [n for n in sys.modules if n == top or n.startswith(top + ".")]:
        del sys.modules[name]
    importlib.invalidate_caches()
    added = root not in sys.path
    if added:
        sys.path.insert(0, root)
    try:
        return importlib.import_module(module_name)
    finally:
        if added and root in sys.path:
            sys.path.remove(root)


def _run_live_call(spec: dict, client: Any) -> TestResult:
    call = spec.get("call", "")
    name = f"{LIVE_NAME}: {call}" if call else LIVE_NAME
    try:
        module_name, _, func_name = str(call).partition(":")
        if not module_name or not func_name:
            return TestResult(name, False, f"call must look like 'module:function', got {call!r}")
        module = _fresh_import(module_name)
        func = getattr(module, func_name, None)
        if not callable(func):
            return TestResult(name, False, f"{module_name} has no function {func_name!r}")
        result = func(client, *spec.get("args", []))
        passed, message = _check_expectation(result, spec.get("expect"))
    except (Exception, SystemExit) as e:
        return TestResult(name, False, _describe_error(e))
    return TestResult(name, passed, message)


class AgentVerifier(BaseVerifier):
    """Syntax check, fixed pytest check, then live calls with a real client."""

    def __init__(self, client_factory: Callable[[], Any] | None = None):
        self._client_factory = client_factory

    def verify(self, exercise_path: str) -> VerifyResult:
        if self._client_factory is None:
            # Load .env first so an AGENT_MODEL set there wins over the course default.
            from dotenv import load_dotenv

            load_dotenv(local.ROOT / ".env")
        with _default_model_env():
            return self._verify(exercise_path)

    def _verify(self, exercise_path: str) -> VerifyResult:
        syntax_ok, syntax_error = local._check_syntax(exercise_path)
        if not syntax_ok:
            return VerifyResult(exercise_path=exercise_path, syntax_ok=False, syntax_error=syntax_error)

        try:
            checks = _find_agent_checks(exercise_path)
        except Exception as e:
            return self._failed(exercise_path, "config", f"could not read curriculum.yaml: {_describe_error(e)}")
        if not checks or not checks.get("fixed"):
            return self._failed(exercise_path, "config", "no agent_checks.fixed for this exercise in curriculum.yaml")

        fixed = checks["fixed"]
        # The fixed check must test the learner's file and must never see the learner's key.
        env = {k: v for k, v in os.environ.items() if k not in ("EXERCISE_MODULE", "ANTHROPIC_API_KEY")}
        try:
            output = local._run_pytest_raw(fixed, env)
        except Exception as e:
            return self._failed(exercise_path, "fixed check", f"could not run {fixed}: {_describe_error(e)}")
        tests, extra = local._parse_pytest_output(output)
        if not tests:
            detail = _collection_error(output)
            message = f"pytest collected no tests from {fixed}" + (f": {detail}" if detail else " (import or syntax error?)")
            tests = [TestResult("fixed check", False, message)]

        live = checks.get("live") or []
        if live and not all(t.passed for t in tests):
            note = "Live check not run: fix the failing tests first (no API call was made)."
            extra = f"{extra}\n{note}" if extra else note
        elif live:
            tests = tests + self._run_live(live)

        return VerifyResult(exercise_path=exercise_path, syntax_ok=True, tests=tests, extra=extra)

    @staticmethod
    def _failed(exercise_path: str, name: str, message: str) -> VerifyResult:
        return VerifyResult(exercise_path=exercise_path, syntax_ok=True, tests=[TestResult(name, False, message)])

    def _run_live(self, live: list[dict]) -> list[TestResult]:
        factory = self._client_factory
        if factory is None:
            if not os.environ.get("ANTHROPIC_API_KEY"):
                return [TestResult(
                    LIVE_NAME,
                    False,
                    "No API key found. Put ANTHROPIC_API_KEY=<your key> in the .env file in the course folder.",
                )]

            def factory():
                import anthropic

                return anthropic.Anthropic(timeout=60, max_retries=1)

        try:
            client = factory()
        except Exception as e:
            return [TestResult(LIVE_NAME, False, f"could not create the Anthropic client: {_describe_error(e)}")]

        return [_run_live_call(spec if isinstance(spec, dict) else {}, client) for spec in live]
