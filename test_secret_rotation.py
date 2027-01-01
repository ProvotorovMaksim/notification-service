import hashlib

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
