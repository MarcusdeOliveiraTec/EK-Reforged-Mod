#!/usr/bin/env python3
"""Inventory REV06 control code from locally decompiled smali.

This tool deliberately does not change smali.  It identifies the smallest set of
DEX volumes that contain the Android/libGDX input path and emits evidence needed
before a control patch can be designed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

TARGETS = (
    "AndroidInput.smali",
    "AndroidMultiTouchHandler.smali",
    "Touchpad.smali",
    "Touchpad$1.smali",
)
EVENTS = ("ACTION_CANCEL", "ACTION_UP", "ACTION_POINTER_UP", "onPause", "onResume", "touchUp", "touchDragged")


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def evidence(path: Path) -> dict[str, object]:
    text = path.read_text("utf-8", errors="replace")
    lines = text.splitlines()
    hits = {
        token: [number for number, line in enumerate(lines, 1) if token in line]
        for token in EVENTS
    }
    return {
        "path": str(path),
        "sha256": digest(path),
        "line_count": len(lines),
        "event_hits": {token: numbers for token, numbers in hits.items() if numbers},
        "methods": [line.strip() for line in lines if line.startswith(".method ")],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("smali_root", type=Path, help="directory produced by baksmali/apktool")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not args.smali_root.is_dir():
        parser.error(f"not a directory: {args.smali_root}")

    files = [path for path in args.smali_root.rglob("*.smali") if path.name in TARGETS]
    report = {
        "tool": "inspect_rev06_controls.py",
        "schema": 1,
        "smali_root": str(args.smali_root),
        "matches": [evidence(path) for path in sorted(files)],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    missing = sorted(set(TARGETS) - {path.name for path in files})
    print(f"matched={len(files)} missing={','.join(missing) if missing else '-'}")
    print(args.output)
    return 0 if files else 2


if __name__ == "__main__":
    raise SystemExit(main())
