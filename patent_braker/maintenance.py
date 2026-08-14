"""Safe local maintenance commands for owner-private Patent Braker data.

This module intentionally uses only the Python standard library so the bundled
``clear_recent_projects.sh`` helper works before the private virtual environment
has been created.
"""

from __future__ import annotations

import argparse
import fcntl
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

APP_DATA_DIRECTORY = "Patent_Braker"
LEGACY_DATA_DIRECTORIES = ("Patent_Breaker",)
SESSION_SUFFIX = ".json"


@dataclass(frozen=True, slots=True)
class ClearProjectsResult:
    """Summary of a recent-project cleanup operation."""

    removed_files: tuple[str, ...]
    missing_directories: tuple[str, ...]
    skipped_entries: tuple[str, ...]

    @property
    def removed_count(self) -> int:
        return len(self.removed_files)

    def to_public(self) -> dict[str, object]:
        return {
            "removed_count": self.removed_count,
            "removed_files": list(self.removed_files),
            "missing_directories": list(self.missing_directories),
            "skipped_entries": list(self.skipped_entries),
        }


def _data_home(explicit: Path | None = None) -> Path:
    if explicit is not None:
        return explicit.expanduser()
    configured = os.getenv("XDG_DATA_HOME", "").strip()
    return Path(configured).expanduser() if configured else Path.home() / ".local" / "share"


def project_data_directories(*, include_legacy: bool = False, data_home: Path | None = None) -> tuple[Path, ...]:
    base = _data_home(data_home)
    names = (APP_DATA_DIRECTORY, *LEGACY_DATA_DIRECTORIES) if include_legacy else (APP_DATA_DIRECTORY,)
    return tuple(base / name for name in names)


def session_directories(*, include_legacy: bool = False, data_home: Path | None = None) -> tuple[Path, ...]:
    return tuple(path / "sessions" for path in project_data_directories(include_legacy=include_legacy, data_home=data_home))


def _instance_is_running(data_directory: Path) -> bool:
    """Return True when the application's advisory instance lock is held."""

    lock_path = data_directory / "patent_braker.instance.lock"
    if not lock_path.exists():
        return False
    if lock_path.is_symlink() or not lock_path.is_file():
        raise ValueError(f"Unsafe instance-lock path: {lock_path}")
    with lock_path.open("a+", encoding="utf-8") as handle:
        acquired = False
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            acquired = True
        except BlockingIOError:
            return True
        finally:
            if acquired:
                try:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
                except OSError:
                    pass
    return False


def ensure_application_stopped(*, include_legacy: bool = False, data_home: Path | None = None) -> None:
    for data_directory in project_data_directories(include_legacy=include_legacy, data_home=data_home):
        if _instance_is_running(data_directory):
            raise RuntimeError(
                "Patent Braker is currently running. Close the browser application and stop its launching Terminal "
                "before clearing recent projects."
            )


def _iter_session_files(directory: Path) -> Iterable[Path]:
    if directory.is_symlink():
        raise ValueError(f"Refusing to use a symbolic-link sessions directory: {directory}")
    if not directory.exists():
        return ()
    if not directory.is_dir():
        raise ValueError(f"The sessions path is not a directory: {directory}")
    entries: list[Path] = []
    for path in sorted(directory.iterdir(), key=lambda item: item.name):
        if path.name.startswith(".") or path.suffix.lower() != SESSION_SUFFIX:
            continue
        entries.append(path)
    return tuple(entries)


def clear_recent_projects(
    *,
    include_legacy: bool = False,
    data_home: Path | None = None,
    directories: Iterable[Path] | None = None,
    dry_run: bool = False,
    require_stopped: bool = True,
) -> ClearProjectsResult:
    """Remove only owner-local saved project JSON files.

    Settings, API keys, logs, diagnostics, exports, runtime metadata, and every
    non-JSON entry are preserved. Symbolic links and non-regular entries are
    never followed or deleted.
    """

    if directories is not None and require_stopped:
        raise ValueError("Explicit session directories may be used only by the already-running local service.")
    if require_stopped:
        ensure_application_stopped(include_legacy=include_legacy, data_home=data_home)

    targets = tuple(Path(path) for path in directories) if directories is not None else session_directories(
        include_legacy=include_legacy, data_home=data_home
    )
    removed: list[str] = []
    missing: list[str] = []
    skipped: list[str] = []
    for directory in targets:
        if not directory.exists():
            missing.append(str(directory))
            continue
        for path in _iter_session_files(directory):
            if path.is_symlink() or not path.is_file():
                skipped.append(str(path))
                continue
            if not dry_run:
                path.unlink()
            removed.append(str(path))
        if not dry_run:
            try:
                fd = os.open(directory, os.O_RDONLY)
            except OSError:
                continue
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
    return ClearProjectsResult(tuple(removed), tuple(missing), tuple(skipped))


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="Patent Braker local maintenance",
        description="Safely clear only owner-local saved recent projects.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    clear = subparsers.add_parser("clear-projects", help="Remove saved recent-project JSON files.")
    clear.add_argument("--yes", action="store_true", help="Skip the interactive confirmation.")
    clear.add_argument("--dry-run", action="store_true", help="List what would be removed without deleting it.")
    clear.add_argument(
        "--include-legacy",
        action="store_true",
        help="Also clear projects from the legacy Patent_Breaker data directory.",
    )
    return parser


def _confirm(paths: tuple[Path, ...]) -> bool:
    if not sys.stdin.isatty():
        print("Refusing a noninteractive cleanup without --yes.", file=sys.stderr)
        return False
    print("Patent Braker will remove only saved recent-project JSON files from:")
    for path in paths:
        print(f"  - {path}")
    print("The API key, settings, logs, diagnostics, exports, and application files are preserved.")
    answer = input("Type CLEAR to continue: ").strip()
    return answer == "CLEAR"


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command != "clear-projects":
        return 2
    directories = session_directories(include_legacy=args.include_legacy)
    if not args.yes and not args.dry_run and not _confirm(directories):
        print("No projects were removed.")
        return 1
    try:
        result = clear_recent_projects(
            include_legacy=args.include_legacy,
            dry_run=args.dry_run,
            require_stopped=True,
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    verb = "Would remove" if args.dry_run else "Removed"
    print(f"{verb} {result.removed_count} saved recent project file(s).")
    for path in result.removed_files:
        print(f"  - {path}")
    if result.skipped_entries:
        print("Skipped unsafe or non-regular entries:")
        for path in result.skipped_entries:
            print(f"  - {path}")
    if result.removed_count == 0:
        print("The recent-project list was already empty.")
    print("Preserved: OpenAI_API_Key, settings, logs, diagnostics, exports, and application files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
