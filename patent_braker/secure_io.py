"""Small helpers for owner-private directories and atomic text writes."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path


def ensure_private_directory(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        path.chmod(0o700)
    except OSError:
        pass
    return path


def atomic_write_text(path: Path, text: str, *, mode: int = 0o600) -> None:
    """Atomically replace ``path`` and flush file contents before the rename.

    A newly created parent is owner-private. An existing user-selected export folder is
    deliberately left unchanged; saving a file must never alter permissions on Downloads,
    Desktop, a shared folder, or another pre-existing directory.
    """

    parent = path.parent
    if parent.exists():
        if not parent.is_dir():
            raise NotADirectoryError(f"The parent path is not a directory: {parent}")
    else:
        parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            parent.chmod(0o700)
        except OSError:
            pass
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    temp_path = Path(temp_name)
    try:
        try:
            os.fchmod(fd, mode)
        except OSError:
            pass
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
        try:
            path.chmod(mode)
        except OSError:
            pass
        try:
            directory_fd = os.open(path.parent, os.O_RDONLY)
        except OSError:
            return
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        try:
            temp_path.unlink(missing_ok=True)
        except OSError:
            pass
