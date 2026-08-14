from __future__ import annotations

import fcntl
import os
import subprocess
import sys
from pathlib import Path

import pytest

from patent_braker.maintenance import clear_recent_projects, project_data_directories, session_directories


def test_clear_recent_projects_removes_only_regular_session_json(tmp_path: Path) -> None:
    sessions = session_directories(data_home=tmp_path)[0]
    sessions.mkdir(parents=True, mode=0o700)
    first = sessions / "first.json"
    second = sessions / "second.JSON"
    first.write_text("{}", encoding="utf-8")
    second.write_text("{}", encoding="utf-8")
    note = sessions / "keep.txt"
    note.write_text("keep", encoding="utf-8")
    nested = sessions / "nested"
    nested.mkdir()
    (nested / "inside.json").write_text("{}", encoding="utf-8")
    outside = tmp_path / "outside.json"
    outside.write_text("outside", encoding="utf-8")
    link = sessions / "linked.json"
    link.symlink_to(outside)

    preview = clear_recent_projects(data_home=tmp_path, dry_run=True, require_stopped=False)
    assert preview.removed_count == 2
    assert first.exists() and second.exists()
    assert str(link) in preview.skipped_entries

    result = clear_recent_projects(data_home=tmp_path, require_stopped=False)
    assert result.removed_count == 2
    assert not first.exists() and not second.exists()
    assert note.read_text(encoding="utf-8") == "keep"
    assert (nested / "inside.json").exists()
    assert link.is_symlink()
    assert outside.read_text(encoding="utf-8") == "outside"


def test_legacy_project_directory_is_opt_in(tmp_path: Path) -> None:
    current, legacy = session_directories(include_legacy=True, data_home=tmp_path)
    current.mkdir(parents=True)
    legacy.mkdir(parents=True)
    (current / "current.json").write_text("{}", encoding="utf-8")
    (legacy / "legacy.json").write_text("{}", encoding="utf-8")

    result = clear_recent_projects(data_home=tmp_path, require_stopped=False)
    assert result.removed_count == 1
    assert not (current / "current.json").exists()
    assert (legacy / "legacy.json").exists()

    result = clear_recent_projects(data_home=tmp_path, include_legacy=True, require_stopped=False)
    assert result.removed_count == 1
    assert not (legacy / "legacy.json").exists()


def test_cleanup_refuses_while_instance_lock_is_held(tmp_path: Path) -> None:
    data_dir = project_data_directories(data_home=tmp_path)[0]
    data_dir.mkdir(parents=True)
    lock_path = data_dir / "patent_braker.instance.lock"
    with lock_path.open("a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(RuntimeError, match="currently running"):
            clear_recent_projects(data_home=tmp_path, require_stopped=True)
        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def test_explicit_directories_are_restricted_to_running_service_use(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="already-running local service"):
        clear_recent_projects(directories=(tmp_path / "sessions",), require_stopped=True)


def test_bundled_shell_cleanup_and_dry_run(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    sessions = session_directories(data_home=tmp_path)[0]
    sessions.mkdir(parents=True)
    target = sessions / "pilot.json"
    target.write_text("{}", encoding="utf-8")
    env = {**os.environ, "XDG_DATA_HOME": str(tmp_path), "PYTHONPATH": str(root)}

    preview = subprocess.run(
        [str(root / "clear_recent_projects.sh"), "--dry-run"],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert preview.returncode == 0, preview.stderr
    assert "Would remove 1" in preview.stdout
    assert target.exists()

    cleared = subprocess.run(
        [str(root / "clear_recent_projects.sh"), "--yes"],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert cleared.returncode == 0, cleared.stderr
    assert "Removed 1" in cleared.stdout
    assert not target.exists()


def test_cli_requires_yes_when_not_interactive(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    env = {**os.environ, "XDG_DATA_HOME": str(tmp_path), "PYTHONPATH": str(root)}
    result = subprocess.run(
        [sys.executable, "-m", "patent_braker.maintenance", "clear-projects"],
        cwd=root,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 1
    assert "without --yes" in result.stderr


def test_launcher_clear_projects_mode_is_direct_and_idempotent(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    sessions = session_directories(data_home=tmp_path)[0]
    sessions.mkdir(parents=True)
    target = sessions / "customer-pilot.json"
    target.write_text("{}", encoding="utf-8")
    env = {**os.environ, "XDG_DATA_HOME": str(tmp_path), "PYTHONPATH": str(root)}

    first = subprocess.run(
        [str(root / "run_patent_braker.sh"), "--clear-projects"],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert first.returncode == 0, first.stderr
    assert "Removed 1 saved recent project" in first.stdout
    assert "Stage 1/6" not in first.stdout
    assert not target.exists()

    second = subprocess.run(
        [str(root / "run_patent_braker.sh"), "--clear-projects"],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert second.returncode == 0, second.stderr
    assert "already empty" in second.stdout


def test_cleanup_refuses_symbolic_link_sessions_directory(tmp_path: Path) -> None:
    real_sessions = tmp_path / "real-sessions"
    real_sessions.mkdir()
    (real_sessions / "outside.json").write_text("{}", encoding="utf-8")
    data_dir = project_data_directories(data_home=tmp_path)[0]
    data_dir.mkdir(parents=True)
    (data_dir / "sessions").symlink_to(real_sessions, target_is_directory=True)

    with pytest.raises(ValueError, match="symbolic-link sessions directory"):
        clear_recent_projects(data_home=tmp_path, require_stopped=False)
    assert (real_sessions / "outside.json").exists()


def test_cleanup_refuses_unsafe_instance_lock_path(tmp_path: Path) -> None:
    data_dir = project_data_directories(data_home=tmp_path)[0]
    data_dir.mkdir(parents=True)
    outside = tmp_path / "outside-lock"
    outside.write_text("", encoding="utf-8")
    (data_dir / "patent_braker.instance.lock").symlink_to(outside)

    with pytest.raises(ValueError, match="Unsafe instance-lock path"):
        clear_recent_projects(data_home=tmp_path, require_stopped=True)
