"""Add new prompt files to prompts/released.json. Existing entries are never rewritten.

Run after adding a prompt version: `uv run python scripts/release_prompts.py`. A released
file whose hash no longer matches is reported and left alone: make a new version instead.
"""

import hashlib
import json
import sys
from pathlib import Path

PROMPTS = Path(__file__).resolve().parents[2] / "prompts"
MANIFEST = PROMPTS / "released.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    released: dict[str, str] = (
        json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    )
    changed = []
    for path in sorted(PROMPTS.glob("*/v*.md")):
        key = path.relative_to(PROMPTS).as_posix()
        if key not in released:
            released[key] = digest(path)
            print(f"released {key}")
        elif released[key] != digest(path):
            changed.append(key)
    text = json.dumps(released, indent=1, sort_keys=True) + "\n"
    MANIFEST.write_text(text, encoding="utf-8", newline="\n")  # LF on Windows too
    for key in changed:
        print(f"{key} was edited after release; restore it and add a new version", file=sys.stderr)
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main())
