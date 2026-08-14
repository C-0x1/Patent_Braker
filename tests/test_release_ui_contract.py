from __future__ import annotations

import ast
import os
import re
import stat
import subprocess
import tomllib
from pathlib import Path

import pytest

from patent_braker.constants import APP_VERSION
from patent_braker.verify import _check_release_tree, _parser_smoke, _runtime_artifact_path, _ui_contract

ROOT = Path(__file__).resolve().parents[1]


def test_all_python_parses_and_compiles() -> None:
    for path in ROOT.rglob("*.py"):
        if any(part in {".venv", "__pycache__"} for part in path.parts):
            continue
        source = path.read_text(encoding="utf-8")
        ast.parse(source, filename=str(path))
        compile(source, str(path), "exec")


def test_shell_scripts_have_valid_syntax_and_executable_mode() -> None:
    for path in ROOT.glob("*.sh"):
        result = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        assert stat.S_IMODE(path.stat().st_mode) & 0o111


def test_javascript_syntax() -> None:
    result = subprocess.run(["node", "--check", str(ROOT / "patent_braker/web/app.js")], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_no_embedded_graphics_runtime_or_probe() -> None:
    requirements = (ROOT / "requirements.txt").read_text().casefold()
    pyproject = (ROOT / "pyproject.toml").read_text().casefold()
    runtime = "\n".join(
        p.read_text(encoding="utf-8", errors="replace")
        for p in (ROOT / "patent_braker").glob("*.py")
        if p.name != "verify.py"
    ).casefold()
    for term in ["pyside", "qtwebengine", "pyqt", "cefpython"]:
        assert term not in requirements
        assert term not in pyproject
        assert term not in runtime
    assert "browser probe" not in runtime


def test_requirements_are_exactly_pinned_and_match_pyproject() -> None:
    pins = {}
    for line in (ROOT / "requirements.txt").read_text().splitlines():
        if line.strip():
            name, version = line.split("==", 1)
            pins[name] = version
    assert len(pins) >= 10
    data = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert data["project"]["version"] == APP_VERSION
    assert sorted(data["project"]["dependencies"]) == sorted(f"{k}=={v}" for k, v in pins.items())


def test_ui_contract_and_parser_smoke() -> None:
    assert _ui_contract(ROOT) == []
    assert _parser_smoke() == []


def test_workflow_copy_is_present_and_responsive() -> None:
    js = (ROOT / "patent_braker/web/app.js").read_text()
    css = (ROOT / "patent_braker/web/app.css").read_text()
    for text in ["Open", "Choose", "Compare", "Typical", "Estimated finish", "Technical progress details"]:
        assert text in js
    assert "@media (max-width: 280px)" in css
    assert ".workflow-step" in css
    assert "overflow-x: hidden" in css
    assert "text-size-adjust: 100%" in css
    assert "min-width: 0" in css


def test_ui_uses_safe_dom_construction() -> None:
    js = (ROOT / "patent_braker/web/app.js").read_text()
    assert "innerHTML" not in js
    assert "eval(" not in js
    assert "new Function" not in js
    assert "document.write" not in js
    assert "textContent" in js
    assert "aria-modal" in js
    assert "role: \"dialog\"" in js


def test_license_metadata_matches_packaged_license() -> None:
    data = tomllib.loads((ROOT / "pyproject.toml").read_text())
    license_text = (ROOT / "LICENSE").read_text()
    assert data["project"]["license"]["text"] == "MIT License"
    assert "License :: OSI Approved :: MIT License" in data["project"]["classifiers"]
    assert license_text.startswith("MIT License")


def test_release_documents_are_current_and_complete() -> None:
    required = [
        "README.md",
        "Usage_Instructions.md",
        "Usage_Instructions.txt",
        "TECHNICAL_NOTES.md",
        "SECURITY.md",
        "PRIVACY.md",
        "RELEASE_NOTES_5.2.0.md",
    ]
    combined = []
    for relative in required:
        path = ROOT / relative
        assert path.is_file(), relative
        text = path.read_text(encoding="utf-8")
        assert "Patent Braker" in text
        combined.append(text)
    current = "\n".join(combined)
    assert "3.3.0" not in current
    assert "4.0.0" not in current
    assert "Patent Braker 5.2.0" in current
    assert (ROOT / "Usage_Instructions.md").read_bytes() == (ROOT / "Usage_Instructions.txt").read_bytes()


def test_branding_and_version_consistent() -> None:
    assert "Patent Braker" in (ROOT / "run_patent_braker.sh").read_text()
    assert "5.2.0" in (ROOT / "pyproject.toml").read_text()
    assert "Patent Braker" in (ROOT / "patent_braker/web/index.html").read_text()
    assert (ROOT / "OpenAI_API_Key").read_bytes() == b""
    assert stat.S_IMODE((ROOT / "OpenAI_API_Key").stat().st_mode) == 0o600


def test_design_plan_handoff_and_search_regression_guards() -> None:
    js = (ROOT / "patent_braker/web/app.js").read_text()
    css = (ROOT / "patent_braker/web/app.css").read_text()
    assert "const command = typeof onClick === \"function\" ? () => onClick() : null;" in js
    assert 'button("Create design plan", "button button-primary", () => openWorkstreamModal()' in js
    assert "Carried-forward design levers" in js
    assert "Saving plan…" in js
    assert "pollingJobIds: new Set()" in js
    assert "ui.leverSearch[level] = input.value" in js
    assert "[hidden] { display: none !important; }" in css


def test_recent_project_cleanup_release_contract() -> None:
    cleanup = ROOT / "clear_recent_projects.sh"
    maintenance = ROOT / "patent_braker/maintenance.py"
    launcher = (ROOT / "run_patent_braker.sh").read_text(encoding="utf-8")
    js = (ROOT / "patent_braker/web/app.js").read_text(encoding="utf-8")
    usage = (ROOT / "Usage_Instructions.md").read_text(encoding="utf-8")

    assert cleanup.is_file() and stat.S_IMODE(cleanup.stat().st_mode) & 0o111
    assert maintenance.is_file()
    assert "--clear-projects" in launcher
    assert 'exec "$ROOT/clear_recent_projects.sh" --yes' in launcher
    assert "/api/recent-sessions/clear" in js
    assert "Clear recent projects?" in js
    assert "OpenAI_API_Key, settings, logs, diagnostics, exports" in js
    assert "./clear_recent_projects.sh --yes" in usage
    assert "./run_patent_braker.sh --clear-projects" in usage
    assert "--dry-run" in usage


def test_release_contains_no_packaged_user_project_history() -> None:
    assert not (ROOT / "sessions").exists()
    assert not (ROOT / ".local").exists()
    assert not (ROOT / ".config").exists()
    packaged_json = [
        path.relative_to(ROOT)
        for path in ROOT.rglob("*.json")
        if not any(part in {"tests", "docs", ".venv", ".git"} for part in path.relative_to(ROOT).parts)
    ]
    # Runtime application assets need no packaged JSON. Machine-readable records
    # under docs/ are validated by docs/tools/validate_documentation.py and are
    # deliberately outside this user-project-history packaging guard.
    assert packaged_json == []

def test_launcher_keeps_customer_release_tree_unmodified() -> None:
    launcher = (ROOT / "run_patent_braker.sh").read_text(encoding="utf-8")
    assert "PYTHONDONTWRITEBYTECODE=1" in launcher
    assert "--editable" not in launcher
    assert "egg-info/build" in launcher


def test_runtime_artifacts_are_ignored_by_customer_verification_but_identifiable_for_packaging() -> None:
    for relative in (Path(".venv/bin/python"), Path("patent_braker/__pycache__/state.pyc"), Path("patent_braker.egg-info/PKG-INFO"), Path("build/lib/module.py")):
        assert _runtime_artifact_path(relative)
    assert not _runtime_artifact_path(Path("patent_braker/state.py"))
    # Normal target verification must remain usable after the launcher creates
    # .venv; strict release-tree cleanliness is checked before packaging.
    issues = _check_release_tree(ROOT, strict_packaging=False)
    assert not any(".venv" in item or "__pycache__" in item or "egg-info" in item for item in issues)
