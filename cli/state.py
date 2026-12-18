"""Progress state — persisted to progress.txt in the course folder.

Override the directory by setting the STATE_DIR env var.
"""

import os
from pathlib import Path

from cli.curriculum import CURRICULUM

_STATE_DIR = Path(os.environ.get("STATE_DIR") or Path(__file__).parent.parent)

STATE_FILE = _STATE_DIR / "progress.txt"


def load_state() -> dict:
    if not STATE_FILE.exists():
        return {"current": CURRICULUM[0].id, "done": [], "verified": []}

    lines = STATE_FILE.read_text().strip().splitlines()
    content = [l.strip() for l in lines if l.strip() and not l.startswith("DON'T")]

    if not content:
        return {"current": CURRICULUM[0].id, "done": [], "verified": []}

    current = content[0]

    done = []
    verified = []
    skipped = []
    for entry in content[1:]:
        if entry.startswith("verified:"):
            verified.append(entry[len("verified:"):])
        elif entry.startswith("skipped:"):
            skipped.append(entry[len("skipped:"):])
        else:
            done.append(entry)

    if not current or current == "COMPLETED":
        return {"current": "", "done": done, "verified": verified, "skipped": skipped}

    return {"current": current, "done": done, "verified": verified, "skipped": skipped}


def save_state(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    lines = ["DON'T EDIT THIS FILE!\n", state["current"] or "COMPLETED"]
    lines.extend(state.get("done", []))
    lines.extend(f"verified:{v}" for v in state.get("verified", []))
    lines.extend(f"skipped:{v}" for v in state.get("skipped", []))
    STATE_FILE.write_text("\n".join(lines) + "\n")


def mark_done(state: dict, item_id: str) -> dict:
    if item_id not in state["done"]:
        state["done"].append(item_id)
    return state


def is_done(state: dict, item_id: str) -> bool:
    return item_id in state["done"]


def mark_verified(state: dict, item_id: str) -> dict:
    if item_id not in state.get("verified", []):
        state.setdefault("verified", []).append(item_id)
    # A pass replaces an earlier skip.
    state["skipped"] = [s for s in state.get("skipped", []) if s != item_id]
    return state


def is_verified(state: dict, item_id: str) -> bool:
    return item_id in state.get("verified", [])


def unmark_verified(state: dict, item_id: str) -> dict:
    state["verified"] = [v for v in state.get("verified", []) if v != item_id]
    return state


def mark_skipped(state: dict, item_id: str) -> dict:
    if item_id not in state.get("skipped", []):
        state.setdefault("skipped", []).append(item_id)
    return state


def is_skipped(state: dict, item_id: str) -> bool:
    return item_id in state.get("skipped", [])
