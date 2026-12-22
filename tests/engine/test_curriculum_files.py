from pathlib import Path

import yaml
from learn_engine import Course
from learn_engine.quiz import load_topics

ROOT = Path(__file__).resolve().parents[2]
PATH_KEYS = ("file", "lesson", "exercise", "original", "hints", "quiz")
EXPECTATIONS = {"non_empty", "startswith", "keys", "equals", "contains", "at_least"}
FIXED_ONLY = {"stop_conditions", "human_approval", "grade"}


def _items():
    data = yaml.safe_load((ROOT / "curriculum.yaml").read_text())
    return [item for stage in data["stages"] for item in stage["items"]]


def _exercises():
    return [item for item in _items() if item["type"] == "exercise"]


def test_item_ids_are_unique():
    ids = [item["id"] for item in _items()]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    assert not duplicates, f"duplicate item ids: {duplicates}"


def test_every_path_in_the_curriculum_exists():
    missing = [
        (item["id"], key, item[key])
        for item in _items()
        for key in PATH_KEYS
        if key in item and not (ROOT / item[key]).exists()
    ]
    assert not missing, f"missing files: {missing}"


def test_every_exercise_uses_the_agent_verifier_with_known_checks():
    for item in _exercises():
        assert item.get("verifier") == "agent", item["id"]
        checks = item.get("agent_checks") or {}
        fixed = checks.get("fixed")
        assert fixed and (ROOT / fixed).exists(), f"{item['id']} has no agent_checks.fixed file"
        live = checks.get("live") or []
        assert bool(live) is (item["id"] not in FIXED_ONLY), f"{item['id']}: only {sorted(FIXED_ONLY)} may skip agent_checks.live"
        for spec in live:
            module, _, func = spec["call"].partition(":")
            assert (ROOT / item["exercise"]) == ROOT / (module.replace(".", "/") + ".py"), spec["call"]
            assert func, spec["call"]
            assert isinstance(spec.get("args", []), list), spec["call"]
            unknown = set(spec["expect"]) - EXPECTATIONS
            assert spec["expect"] and not unknown, f"{item['id']} uses unknown expectations: {unknown}"


def test_every_exercise_has_the_course_fields():
    for item in _exercises():
        for key in ("lesson", "exercise", "original", "hints", "quiz"):
            assert item.get(key), f"{item['id']} is missing `{key}`"


def test_exercise_files_match_their_originals():
    for item in _exercises():
        exercise = (ROOT / item["exercise"]).read_bytes()
        original = (ROOT / item["original"]).read_bytes()
        assert exercise == original, f"{item['exercise']} differs from {item['original']}"


def test_every_file_under_exercises_has_an_identical_original():
    for path in (ROOT / "exercises").rglob("*"):
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        copy = ROOT / "originals" / path.relative_to(ROOT / "exercises")
        assert copy.exists(), f"{path} has no copy in originals/"
        assert path.read_bytes() == copy.read_bytes(), f"{path} differs from {copy}"


def test_every_exercise_has_three_hints():
    for item in _exercises():
        text = (ROOT / item["hints"]).read_text()
        assert [f"## Hint {n}" in text for n in (1, 2, 3)] == [True] * 3, item["hints"]


def test_stage_quiz_questions_point_at_real_items():
    items = {item["id"] for item in _items()}
    quizzes = {item["quiz"] for item in _items() if item.get("quiz")}
    for rel in quizzes:
        data = yaml.safe_load((ROOT / rel).read_text())
        assert len(data["questions"]) >= 4, rel
        for q in data["questions"]:
            assert q["related_item"] in items, f"{q['id']} points at {q['related_item']}"
            assert q["answer"] in q["options"], q["id"]


def test_every_lesson_page_has_a_title_and_no_chat_include():
    lessons = {item["file"] for item in _items() if item["type"] == "lesson"}
    lessons |= {item["lesson"] for item in _exercises()}
    for rel in sorted(lessons):
        html = (ROOT / rel).read_text()
        assert "<title>" in html, f"{rel} has no <title>"
        assert "assets/ask" not in html, f"{rel} still has the chat include"


def test_every_lesson_markdown_source_is_built():
    for md in (ROOT / "lessons").rglob("*.md"):
        assert md.with_suffix(".html").exists(), f"{md} has no built .html"


def test_every_lesson_html_has_a_markdown_source():
    for html in (ROOT / "lessons").rglob("*.html"):
        assert html.with_suffix(".md").exists(), f"{html} has no Markdown source"


def test_a_quiz_shared_by_several_items_is_loaded_once():
    with_quiz = [it for it in Course(ROOT, name="ai-agents-learn").items if it.quiz_path]
    assert len(with_quiz) == 42
    topics = load_topics(with_quiz)
    assert len(topics) == 9
    assert [len(t.questions) for t in topics] == [8, 5, 5, 5, 5, 5, 10, 5, 5]
