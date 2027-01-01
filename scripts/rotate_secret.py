#!/usr/bin/env python3
"""Atomically rotate one secret reference; never print the secret value."""

import argparse
import hashlib
import os
import secrets
import stat
import sys
from pathlib import Path


def rotate(path: Path, value: str, expected_sha256: str | None = None) -> str:
    if not value or "\n" in value or "\r" in value:
        raise ValueError("secret must be one non-empty line")
    if expected_sha256:
        current = hashlib.sha256(path.read_bytes().rstrip(b"\n")).hexdigest()
        if not secrets.compare_digest(current, expected_sha256):
            raise RuntimeError("current secret fingerprint does not match")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and stat.S_IMODE(path.stat().st_mode) != 0o600:
        raise PermissionError("secret file must be mode 0600")
    backup = path.with_name(path.name + ".previous")
    if path.exists():
        backup.write_bytes(path.read_bytes())
        os.chmod(backup, 0o600)
    tmp = path.with_name(path.name + ".new")
    tmp.write_text(value + "\n", encoding="utf-8")
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)
    return hashlib.sha256(value.encode()).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--expected-sha256")
    args = parser.parse_args(argv)
    value = sys.stdin.readline().rstrip("\r\n")
    fingerprint = rotate(args.path, value, args.expected_sha256)
    print(f"rotated path={args.path} sha256={fingerprint}")


if __name__ == "__main__":
    main()
