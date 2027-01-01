#!/usr/bin/env python3
"""Atomically rotate one secret reference; never print the secret value."""

import argparse
import fcntl
import hashlib
import os
import secrets
import stat
import sys
import tempfile
from pathlib import Path


def rotate(path: Path, value: str, expected_sha256: str | None = None) -> str:
    if not value or "\n" in value or "\r" in value:
        raise ValueError("secret must be one non-empty line")
    if expected_sha256:
        current = hashlib.sha256(path.read_bytes().rstrip(b"\n")).hexdigest()
        if not secrets.compare_digest(current, expected_sha256):
            raise RuntimeError("current secret fingerprint does not match")
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    if path.parent.is_symlink() or stat.S_IMODE(path.parent.stat().st_mode) != 0o700:
        raise PermissionError("secret directory must be a non-symlink mode 0700")
    if path.is_symlink():
        raise PermissionError("secret path must not be a symlink")

    lock_path = path.with_name(path.name + ".lock")
    lock_fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_RDWR | os.O_NOFOLLOW, 0o600) \
        if not lock_path.exists() else os.open(lock_path, os.O_RDWR | os.O_NOFOLLOW)
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(lock_fd)
        raise RuntimeError("secret rotation already running") from None

    backup = path.with_name(path.name + ".previous")
    tmp = None
    backup_tmp = None
    old = None
    try:
        if backup.is_symlink():
            raise PermissionError("backup path must not be a symlink")
        if path.exists():
            if stat.S_IMODE(path.stat().st_mode) != 0o600:
                raise PermissionError("secret file must be mode 0600")
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
            try:
                old = os.read(fd, 1024 * 1024)
            finally:
                os.close(fd)
            current = hashlib.sha256(old.rstrip(b"\n")).hexdigest()
            if expected_sha256 and not secrets.compare_digest(current, expected_sha256):
                raise RuntimeError("current secret fingerprint does not match")

        fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".new", dir=path.parent)
        tmp = Path(tmp_name)
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write((value + "\n").encode())
            stream.flush()
            os.fsync(stream.fileno())

        if old is not None:
            fd, backup_name = tempfile.mkstemp(prefix=backup.name + ".", dir=path.parent)
            backup_tmp = Path(backup_name)
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(old)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(backup_tmp, backup)
            backup_tmp = None
        os.replace(tmp, path)
        tmp = None
        return hashlib.sha256(value.encode()).hexdigest()
    except Exception:
        if tmp is not None:
            tmp.unlink(missing_ok=True)
        if backup_tmp is not None:
            backup_tmp.unlink(missing_ok=True)
        if old is not None and not path.exists():
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(old)
        raise
    finally:
        fcntl.flock(lock_fd, fcntl.LOCK_UN)
        os.close(lock_fd)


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
