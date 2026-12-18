"""Skipping an exercise: advances past the verify gate, shows as skipped, and a later pass clears it."""

from cli import main
from cli import state as st


def test_skip_exercise(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "STATE_FILE", tmp_path / "progress.txt")
    monkeypatch.setattr(main, "show_item", lambda *a, **k: None)
    monkeypatch.setattr(main, "_run_stage_quiz", lambda *a, **k: None)
    ex = next(it for it in main.CURRICULUM if it.has_verifier)
    after = main.CURRICULUM[main.get_index(ex.id) + 1]
    state = {"current": ex.id, "done": [], "verified": []}

    assert main.action_next(ex, state) is ex  # n is still blocked
    assert main.action_next(ex, state, skip=True) is after

    saved = st.load_state()
    assert saved["current"] == after.id
    assert st.is_done(saved, ex.id) and st.is_skipped(saved, ex.id)

    assert main.action_next(ex, saved) is after  # back on a skipped exercise, n moves on

    st.mark_verified(saved, ex.id)  # passing it later clears the skip
    st.save_state(saved)
    assert not st.is_skipped(st.load_state(), ex.id)
