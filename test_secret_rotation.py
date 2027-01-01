import hashlib
import os
import threading

import pytest

from scripts.rotate_secret import rotate


def test_synthetic_rotation_is_atomic_and_mode_600(tmp_path):
    path = tmp_path / "client-secret"
    path.write_text("old-synthetic\n")
    path.chmod(0o600)
    old_sha = hashlib.sha256(b"old-synthetic").hexdigest()
    new_sha = rotate(path, "new-synthetic", old_sha)
    assert new_sha == hashlib.sha256(b"new-synthetic").hexdigest()
    assert path.read_text() == "new-synthetic\n"
    assert path.with_name("client-secret.previous").read_text() == "old-synthetic\n"
    assert path.stat().st_mode & 0o777 == 0o600


def test_rotation_refuses_unexpected_previous_value(tmp_path):
    path = tmp_path / "client-secret"
    path.write_text("actual\n")
    path.chmod(0o600)
    with pytest.raises(RuntimeError):
        rotate(path, "new", "0" * 64)


def test_rotation_refuses_symlink_secret(tmp_path):
    target = tmp_path / "real"
    target.write_text("old\n")
    target.chmod(0o600)
    path = tmp_path / "client-secret"
    path.symlink_to(target)
    with pytest.raises(PermissionError):
        rotate(path, "new")


def test_rotation_serializes_concurrent_callers(tmp_path):
    path = tmp_path / "client-secret"
    path.write_text("old\n")
    path.chmod(0o600)
    lock = path.with_name(path.name + ".lock")
    fd = os.open(lock, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        import fcntl
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(RuntimeError):
            rotate(path, "new")
    finally:
        os.close(fd)
