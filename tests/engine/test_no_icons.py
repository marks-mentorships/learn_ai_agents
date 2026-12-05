import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def test_no_icons_in_engine_or_curriculum():
    files = [*ROOT.glob("cli/*.py"), *ROOT.glob("quiz/*.py"), *ROOT.glob("verifier/*.py"), ROOT / "curriculum.yaml"]
    bad = [(f.name, ch) for f in files for ch in f.read_text() if unicodedata.category(ch) == "So"]
    assert not bad, f"icons found: {bad[:10]}"
