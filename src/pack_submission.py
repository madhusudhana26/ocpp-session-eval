#!/usr/bin/env python3
"""Build the single submission ZIP. README.md at archive root. No secrets, no video."""

from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
ZIP_PATH = DIST / "ocpp-session-eval.zip"

ALLOW = [
    "README.md",
    "DESIGN.md",
    "PLAN.md",
    "LICENSE",
    "NOTICE",
    "requirements.txt",
    ".env.example",
    "domain/brief.md",
    "walkthrough/storyboard.md",
]
ALLOW_DIRS = ["tasks", "expected", "src", "results"]
SKIP_NAMES = {".env", ".DS_Store"}
SKIP_SUFFIX = {".pyc", ".zip", ".mp4", ".png"}
SKIP_DIR_PARTS = {"__pycache__", ".git", "diag-blind-eval", "build"}


def keep(path: Path) -> bool:
    rel = path.relative_to(ROOT)
    if path.name in SKIP_NAMES or path.suffix.lower() in SKIP_SUFFIX:
        return False
    if any(p in SKIP_DIR_PARTS for p in rel.parts):
        return False
    return True


def add_file(zf: zipfile.ZipFile, path: Path) -> None:
    if not keep(path):
        return
    arc = path.relative_to(ROOT).as_posix()
    zf.write(path, arc)


def main() -> None:
    DIST.mkdir(exist_ok=True)
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel in ALLOW:
            add_file(zf, ROOT / rel)
        for d in ALLOW_DIRS:
            base = ROOT / d
            if not base.exists():
                continue
            for p in sorted(base.rglob("*")):
                if p.is_file():
                    add_file(zf, p)
    names = zipfile.ZipFile(ZIP_PATH).namelist()
    assert "README.md" in names, "README.md must be at ZIP root"
    assert not any(n.lower().endswith(".mp4") for n in names)
    assert not any(n.endswith(".env") for n in names)
    digest = hashlib.sha256(ZIP_PATH.read_bytes()).hexdigest().upper()
    print(f"Wrote {ZIP_PATH} bytes={ZIP_PATH.stat().st_size} sha256={digest} entries={len(names)}")
    if ZIP_PATH.stat().st_size > 50 * 1024 * 1024:
        raise SystemExit("ZIP exceeds 50 MB")


if __name__ == "__main__":
    main()
