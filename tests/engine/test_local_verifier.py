"""Engine tests for LocalVerifier: syntax check, pytest run and result parsing."""

import textwrap

import yaml

from verifier import local
from verifier.local import LocalVerifier

SOLVED = '''
def say():
    return "hello"
'''

SCAFFOLD = '''
def say():
    raise NotImplementedError("write say")
'''

TEST = '''
from exercises.demo import say


def test_say_returns_hello():
    assert say() == "hello", "say() should return 'hello'."


def test_passes():
    assert True
'''


def make_course(tmp_path, monkeypatch, exercise=SOLVED, test=TEST):
    (tmp_path / "exercises").mkdir()
    (tmp_path / "tests").mkdir()
    path = tmp_path / "exercises" / "demo.py"
    path.write_text(textwrap.dedent(exercise))
    (tmp_path / "tests" / "test_demo.py").write_text(textwrap.dedent(test))
    item = {"id": "demo", "type": "exercise", "exercise": "exercises/demo.py",
            "test": "tests/test_demo.py", "verifier": "local"}
    (tmp_path / "curriculum.yaml").write_text(yaml.safe_dump({"stages": [{"id": "s", "title": "S", "items": [item]}]}))
    monkeypatch.setattr(local, "ROOT", tmp_path)
    monkeypatch.setattr(local, "CURRICULUM_PATH", tmp_path / "curriculum.yaml")
    return str(path)


def by_name(result):
    return {t.name: t for t in result.tests}


def test_solved_exercise_passes(tmp_path, monkeypatch):
    result = LocalVerifier().verify(make_course(tmp_path, monkeypatch))
    assert result.passed, result.tests


def test_failed_test_carries_its_error_line(tmp_path, monkeypatch):
    result = LocalVerifier().verify(make_course(tmp_path, monkeypatch, exercise=SCAFFOLD))
    tests = by_name(result)
    assert not result.passed
    assert "NotImplementedError: write say" in tests["test_say_returns_hello"].message
    assert tests["test_passes"].passed and not tests["test_passes"].message


def test_assertion_and_pytest_fail_messages_are_kept(tmp_path, monkeypatch):
    test = '''
    import pytest


    def test_asserts():
        assert 1 == 2, "Return the cleaned text."


    def test_calls_fail():
        pytest.fail("still raises NotImplementedError")
    '''
    tests = by_name(LocalVerifier().verify(make_course(tmp_path, monkeypatch, test=test)))
    assert "Return the cleaned text." in tests["test_asserts"].message
    assert tests["test_calls_fail"].message == "still raises NotImplementedError"


def test_collection_error_names_the_cause(tmp_path, monkeypatch):
    test = "import module_that_does_not_exist\n\n\ndef test_x():\n    assert True\n"
    result = LocalVerifier().verify(make_course(tmp_path, monkeypatch, test=test))
    assert not result.passed
    assert len(result.tests) == 1
    assert "module_that_does_not_exist" in result.tests[0].message


def test_parse_maps_messages_by_test_name():
    output = textwrap.dedent('''
        tests/test_demo.py::test_a FAILED
        tests/test_demo.py::test_b[1] FAILED
        tests/test_demo.py::test_c PASSED

        =================================== FAILURES ===================================
        ____________________________________ test_a ____________________________________
        tests/test_demo.py:3: in test_a
            assert 1 == 2
        E   assert 1 == 2
        __________________________________ test_b[1] ___________________________________
        tests/test_demo.py:6: in test_b
            boom()
        E   ValueError: bad value
        E   second line
        =========================== short test summary info ============================
        FAILED tests/test_demo.py::test_a - assert 1 == 2
    ''')
    tests, _ = local._parse_pytest_output(output)
    assert [(t.name, t.passed, t.message) for t in tests] == [
        ("test_a", False, "assert 1 == 2"),
        ("test_b[1]", False, "ValueError: bad value"),
        ("test_c", True, ""),
    ]


def test_unreadable_exercise_fails_instead_of_raising(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch)
    with open(path, "wb") as f:
        f.write(b"\xff\xfe\x00bad bytes")
    result = LocalVerifier().verify(path)
    assert not result.syntax_ok
    assert "Could not read" in result.syntax_error


def test_missing_exercise_fails_instead_of_raising(tmp_path, monkeypatch):
    path = make_course(tmp_path, monkeypatch)
    (tmp_path / "exercises" / "demo.py").unlink()
    result = LocalVerifier().verify(path)
    assert not result.syntax_ok
    assert "Could not read" in result.syntax_error
