#!/usr/bin/env python3
"""Validate supplied REV06 DEX volumes without copying proprietary content."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

DEX_NAME = re.compile(r"classes(?:[2-9]|[1-9][0-9]+)?\.dex$|classes\.dex$")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def record(path: Path) -> dict[str, object]:
    data = path.read_bytes()
    if len(data) < 0x70 or not data.startswith(b"dex\n") or data[7:8] != b"\0":
        raise ValueError(f"invalid DEX header: {path}")
    declared = struct.unpack_from("<I", data, 0x20)[0]
    if declared != len(data):
        raise ValueError(f"DEX size mismatch: {path}: header={declared}, file={len(data)}")
    return {"name": path.name, "size": len(data), "sha256": sha256(path), "dex_version": data[4:7].decode("ascii")}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dex_dir", type=Path)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    if not args.dex_dir.is_dir():
        parser.error(f"not a directory: {args.dex_dir}")
    dexes = sorted((path for path in args.dex_dir.iterdir() if DEX_NAME.fullmatch(path.name)), key=lambda p: (len(p.name), p.name))
    if not dexes:
        parser.error("no classes*.dex files found")
    try:
        volumes = [record(path) for path in dexes]
    except ValueError as error:
        parser.error(str(error))
    payload = {"schema": 1, "volumes": volumes}
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    for volume in volumes:
        print(f"{volume['name']}\t{volume['size']}\t{volume['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
