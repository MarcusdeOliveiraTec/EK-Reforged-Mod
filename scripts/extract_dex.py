#!/usr/bin/env python3
"""Extract DEX files from a locally supplied APK; never publish output."""
import argparse
import hashlib
import re
import zipfile
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("apk", type=Path)
p.add_argument("--output", type=Path, default=Path("local/dex"))
a = p.parse_args()
with a.apk.open("rb") as f:
    print("APK SHA256:", hashlib.file_digest(f, "sha256").hexdigest())
with zipfile.ZipFile(a.apk) as z:
    names = [n for n in z.namelist() if re.fullmatch(r"classes(?:[0-9]+)?\.dex", n)]
    if not names or len(names) != len(set(names)):
        raise SystemExit("DEX entries missing or duplicated")
    a.output.mkdir(parents=True, exist_ok=True)
    for n in names:
        data = z.read(n)
        if not data.startswith(b"dex\n"):
            raise SystemExit("Invalid DEX header: " + n)
        (a.output / n).write_bytes(data)
        print(n, len(data), hashlib.sha256(data).hexdigest())
