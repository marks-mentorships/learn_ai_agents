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

A live call can also reach Snowflake. `with` lists the resources passed to the
function, in order, before `args` (default `[client]`):

    live:
      - call: "exercises.stage3.run_sql:answer"
        with: [client, snowflake]
        args: ["How many customers are there?"]
        expect: {contains: {answer: "100"}}

The fixed part runs the pytest file against the learner's module with a fake
client (and `fake_conn` for SQL). The live part runs only when the fixed part
passed with at least one test: it imports the learner's module fresh, builds only
the resources some live call lists, calls `func(*resources, *args)`, and checks
the result against one expectation. The Snowflake connection uses
`SNOWFLAKE_CONNECTION` (default `learn`) and is closed after the run.
See ADR 0002.
"""

from __future__ import annotations

import contextlib
import importlib
import os
import subprocess
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable

from learn_engine import BaseVerifier, TestResult, VerifyResult, find_item_spec
from learn_engine.verifiers.local import check_syntax, collection_error, parse_pytest_output, run_pytest, shorten

ROOT = Path(os.environ.get("COURSE_ROOT") or Path(__file__).parent.parent)
DEFAULT_MODEL = "claude-haiku-5-5"
LIVE_NAME = "live call"
DEFAULT_SNOWFLAKE_CONNECTION = "learn"
RESOURCES = ("client", "snowflake")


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


def _describe_error(error: BaseException) -> str:
    message = f"{type(error).__name__}: {error}"
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        message = message.replace(key, "[key hidden]")
    return shorten(message)


def _fold(text: str) -> str:
    return text.strip().casefold()


def _same(actual: Any, wanted: Any) -> bool:
    """Strings compare case-insensitively after strip; anything else compares with ==."""
    if isinstance(wanted, str):
        return isinstance(actual, str) and _fold(actual) == _fold(wanted)
    return actual == wanted


def _holds(actual: Any, wanted: Any) -> bool:
    """True when `actual` is a string that contains str(wanted), ignoring case."""
    return isinstance(actual, str) and _fold(str(wanted)) in _fold(actual)


def _check_expectation(result: Any, expect: dict) -> tuple[bool, str]:
    """Return (passed, message). All keys in `expect` must hold.

    `startswith`, `contains` and string values in `equals` ignore case and surrounding
    whitespace, so `SELECT` matches `select`. `keys` and `non_empty` are exact.
    `contains` takes a string (the result must be a string holding it) or a mapping
    (each result[key] must be a string holding the value; numbers compare as text).
    `at_least` takes a mapping: the result must be a dict and each result[key] a number
    (int, float or Decimal, not bool) that is >= the value.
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
                return False, f"expected a non-empty result, got {shorten(repr(result))}"
        elif key == "startswith":
            if not isinstance(result, str) or not _fold(result).startswith(_fold(str(wanted))):
                return False, f"expected text starting with {wanted!r}, got {shorten(repr(result))}"
        elif key == "contains":
            if isinstance(wanted, dict):
                if not isinstance(result, dict):
                    return False, f"expected a dict, got {type(result).__name__}"
                wrong = {k: result.get(k, "<missing>") for k, v in wanted.items() if not _holds(result.get(k), v)}
                if wrong:
                    return False, f"expected text containing {shorten(repr(wanted))}, got {shorten(repr(wrong))} for the differing keys"
            elif isinstance(wanted, (list, tuple, set, frozenset)):
                return False, f"contains must be a string or a mapping, got {type(wanted).__name__}"
            elif not _holds(result, wanted):
                return False, f"expected text containing {wanted!r}, got {shorten(repr(result))}"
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
                return False, f"expected {shorten(repr(wanted))}, got {shorten(repr(wrong))} for the differing keys"
        elif key == "at_least":
            if not isinstance(result, dict):
                return False, f"expected a dict, got {type(result).__name__}"
            for k, v in wanted.items():
                actual = result.get(k, "<missing>")
                # bool is an int subclass, so True would pass `>= 1`; refuse it
                if isinstance(actual, bool) or not isinstance(actual, (int, float, Decimal)) or not actual >= v:
                    return False, f"expected {k} >= {v}, got {shorten(repr(actual))}"
        else:
            return False, f"unknown expectation {key!r}"
    return True, ""


def _fresh_import(module_name: str):
    """Import `module_name` from the course root, dropping any cached copy first."""
    root = str(ROOT)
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


def _run_live_call(spec: dict, resources: list) -> TestResult:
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
        result = func(*resources, *spec.get("args", []))
        passed, message = _check_expectation(result, spec.get("expect"))
    except (Exception, SystemExit) as e:
        return TestResult(name, False, _describe_error(e))
    return TestResult(name, passed, message)


class AgentVerifier(BaseVerifier):
    """Syntax check, fixed pytest check, then live calls with a real client."""

    def __init__(
        self,
        client_factory: Callable[[], Any] | None = None,
        snowflake_factory: Callable[[], Any] | None = None,
    ):
        self._client_factory = client_factory
        self._snowflake_factory = snowflake_factory

    def verify(self, exercise_path: str) -> VerifyResult:
        if self._client_factory is None:
            # Re-read .env on every verify so an edit is seen without a restart, and so an
            # AGENT_MODEL set there wins over the course default. Empty values are skipped:
            # the `ANTHROPIC_API_KEY=` placeholder must not hide a key exported in the shell.
            from dotenv import dotenv_values

            for key, value in dotenv_values(ROOT / ".env").items():
                if value:
                    os.environ[key] = value
        with _default_model_env():
            return self._verify(exercise_path)

    def _verify(self, exercise_path: str) -> VerifyResult:
        syntax_ok, syntax_error = check_syntax(exercise_path)
        if not syntax_ok:
            return VerifyResult(exercise_path=exercise_path, syntax_ok=False, syntax_error=syntax_error)

        try:
            checks = (find_item_spec(ROOT, exercise_path) or {}).get("agent_checks")
        except Exception as e:
            return self._failed(exercise_path, "config", f"could not read curriculum.yaml: {_describe_error(e)}")
        if not checks or not checks.get("fixed"):
            return self._failed(exercise_path, "config", "no agent_checks.fixed for this exercise in curriculum.yaml")

        fixed = checks["fixed"]
        # The fixed check must test the learner's file and must never see the learner's key.
        env = {k: v for k, v in os.environ.items() if k not in ("EXERCISE_MODULE", "ANTHROPIC_API_KEY")}
        try:
            output, code = run_pytest(ROOT, fixed, env=env)
        except subprocess.TimeoutExpired as e:
            return self._failed(exercise_path, "fixed check", f"{fixed} took longer than {e.timeout:g} seconds and was stopped. Is there an endless loop?")
        except Exception as e:
            return self._failed(exercise_path, "fixed check", f"could not run {fixed}: {_describe_error(e)}")
        tests, extra = parse_pytest_output(output)
        if not tests:
            detail = collection_error(output)
            message = f"pytest collected no tests from {fixed}" + (f": {detail}" if detail else " (import or syntax error?)")
            tests = [TestResult("fixed check", False, message)]
        elif code != 0 and all(t.passed for t in tests):  # it died before it ran every test: no live call
            tests.append(TestResult("fixed check", False, f"pytest stopped early with exit code {code}: {collection_error(output)}"))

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

    def _client_factory_or_error(self) -> tuple[Callable[[], Any] | None, str]:
        if self._client_factory is not None:
            return self._client_factory, ""
        if not os.environ.get("ANTHROPIC_API_KEY"):
            return None, "No API key found. Put ANTHROPIC_API_KEY=<your key> in the .env file in the course folder."

        def factory():
            import anthropic

            return anthropic.Anthropic(timeout=60, max_retries=1)

        return factory, ""

    def _snowflake_factory_or_default(self) -> Callable[[], Any]:
        if self._snowflake_factory is not None:
            return self._snowflake_factory

        def factory():
            import snowflake.connector

            return snowflake.connector.connect(
                connection_name=os.environ.get("SNOWFLAKE_CONNECTION", DEFAULT_SNOWFLAKE_CONNECTION)
            )

        return factory

    def _run_live(self, live: list[dict]) -> list[TestResult]:
        specs = [spec if isinstance(spec, dict) else {} for spec in live]

        # Validate every `with` before any resource is built.
        needs: list[list[str]] = []
        errors: list[TestResult] = []
        for spec in specs:
            entries, error = _read_with(spec)
            needs.append(entries)
            if error:
                call = spec.get("call", "")
                errors.append(TestResult(f"{LIVE_NAME}: {call}" if call else LIVE_NAME, False, error))
        if errors:
            return errors

        wanted = {name for entries in needs for name in entries}
        resources: dict[str, Any] = {}
        failures: dict[str, TestResult] = {}
        try:
            if "client" in wanted:
                factory, problem = self._client_factory_or_error()
                if factory is None:
                    failures["client"] = TestResult(LIVE_NAME, False, problem)
                else:
                    try:
                        resources["client"] = factory()
                    except Exception as e:
                        failures["client"] = TestResult(
                            LIVE_NAME, False, f"could not create the Anthropic client: {_describe_error(e)}"
                        )
            if "snowflake" in wanted:
                name = os.environ.get("SNOWFLAKE_CONNECTION", DEFAULT_SNOWFLAKE_CONNECTION)
                try:
                    resources["snowflake"] = self._snowflake_factory_or_default()()
                except Exception as e:
                    failures["snowflake"] = TestResult(
                        LIVE_NAME,
                        False,
                        f"could not connect to Snowflake with [{name}] from ~/.snowflake/connections.toml: {_describe_error(e)}",
                    )

            results = list(failures.values())
            for spec, entries in zip(specs, needs):
                if any(entry in failures for entry in entries):
                    continue
                results.append(_run_live_call(spec, [resources[entry] for entry in entries]))
            return results
        finally:
            connection = resources.get("snowflake")
            if connection is not None:
                try:
                    connection.close()
                except Exception:
                    pass


def _read_with(spec: dict) -> tuple[list[str], str]:
    """Return (resource names, error message) for a live spec's `with`."""
    entries = spec.get("with", ["client"])
    if not isinstance(entries, list):
        return [], f"with must be a list of {' and/or '.join(RESOURCES)}, got {shorten(repr(entries))}"
    seen: list[str] = []
    for entry in entries:
        if entry not in RESOURCES:
            return [], f"with has an unknown entry {shorten(repr(entry))}; allowed entries are {', '.join(RESOURCES)}"
        if entry in seen:
            return [], f"with lists {entry!r} more than once"
        seen.append(entry)
    return seen, ""
