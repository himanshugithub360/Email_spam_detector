"""The Docker image copies modules by name: every module the server imports must be on that list."""

import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent


def test_dockerfile_copies_every_module_the_server_needs():
    copied = set(re.findall(r"\b(\w+)\.py\b", (BASE / "Dockerfile").read_text(encoding="utf-8")))
    needed, todo = set(), ["api"]
    while todo:
        name = todo.pop()
        if name in needed:
            continue
        needed.add(name)
        source = (BASE / f"{name}.py").read_text(encoding="utf-8")
        todo += [m for m in re.findall(r"^\s*(?:from|import) (\w+)", source, re.M) if (BASE / f"{m}.py").exists()]
    assert needed <= copied, f"Missing from the Dockerfile: {sorted(needed - copied)}"
