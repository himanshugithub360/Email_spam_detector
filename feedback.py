"""Opt-in feedback: users can tell us when a verdict was wrong.

Corrections are appended to a JSON-lines file, and `python train.py --feedback <file>`
adds them to the training data. Nothing is stored unless the user presses a
feedback button in the app.
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

from spam_utils import BASE_DIR

MAX_FILE_BYTES = 5 * 1024 * 1024  # stop collecting once the file reaches 5 MB
_lock = threading.Lock()


def feedback_path() -> Path:
    configured = os.environ.get("SPAMFINDER_FEEDBACK")
    if configured:
        return Path(configured)
    default = BASE_DIR / "feedback" / "feedback.jsonl"
    try:
        default.parent.mkdir(parents=True, exist_ok=True)
        if os.access(default.parent, os.W_OK):
            return default
    except OSError:
        pass
    # Read-only install (e.g. Docker as a non-root user): fall back to the temp folder.
    return Path(tempfile.gettempdir()) / "spamfinder" / "feedback.jsonl"


def save_feedback(text: str, predicted_level: str, correct_label: str, note: str = "") -> bool:
    path = feedback_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "text": text,
        "predicted_level": predicted_level,
        "correct_label": correct_label,
        "note": note[:300],
    }
    with _lock:
        if path.exists() and path.stat().st_size > MAX_FILE_BYTES:
            return False
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return True


def feedback_count() -> int:
    path = feedback_path()
    if not path.exists():
        return 0
    with path.open(encoding="utf-8") as f:
        return sum(1 for _ in f)
