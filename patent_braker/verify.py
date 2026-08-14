"""Deterministic release, local-service, parser, privacy, and optional API verification."""

from __future__ import annotations

import argparse
import hashlib
import http.client
import http.cookiejar
import importlib
import importlib.metadata
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import tempfile
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from urllib.parse import urlparse

from .config import (
    AppSettings,
    ConfigurationError,
    data_directory,
    key_file_path,
    load_api_key,
    load_settings,
    log_directory,
    project_root,
    sessions_directory,
    settings_directory,
)
from .constants import APP_NAME, APP_VERSION, MINIMUM_PYTHON
from .patent_source import parse_patent_html
from .secure_io import atomic_write_text, ensure_private_directory
from .session_store import save_project_session
from .web_server import create_server

REQUIRED_FILES = (
    "README.md",
    "Usage_Instructions.md",
    "Usage_Instructions.txt",
    "TECHNICAL_NOTES.md",
    "SECURITY.md",
    "PRIVACY.md",
    "RELEASE_NOTES_5.2.0.md",
    "VALIDATION_REPORT.txt",
    "OpenAI_API_Key",
    "requirements.txt",
    "pyproject.toml",
    "run_patent_braker.sh",
    "clear_recent_projects.sh",
    "verify_installation.sh",
    "patent_braker/maintenance.py",
    "patent_braker/web/index.html",
    "patent_braker/web/app.css",
    "patent_braker/web/app.js",
)

IMPORTS = {
    "openai": "OpenAI SDK",
    "pydantic": "Pydantic",
    "httpx": "HTTPX",
    "bs4": "Beautiful Soup",
}

FORBIDDEN_RUNTIME_TERMS = (
    "PySide6",
    "QtWebEngine",
    "QtWebEngineWidgets",
    "QTWEBENGINE_CHROMIUM_FLAGS",
)


def _duration(seconds: float) -> str:
    total = max(0, int(round(seconds)))
    minutes, seconds = divmod(total, 60)
    if minutes:
        return f"{minutes}m {seconds:02d}s"
    return f"{seconds}s"


def _version(distribution: str) -> str:
    try:
        return importlib.metadata.version(distribution)
    except importlib.metadata.PackageNotFoundError:
        return "missing"


def _requirements(root: Path) -> dict[str, str]:
    expected: dict[str, str] = {}
    for raw in (root / "requirements.txt").read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([^\s;]+)", line)
        if not match:
            raise ValueError(f"requirements.txt is not exactly pinned: {raw!r}")
        expected[match.group(1)] = match.group(2)
    return expected


RUNTIME_ARTIFACT_NAMES = {
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "build",
    "dist",
}


def _runtime_artifact_path(relative: Path) -> bool:
    return any(part in RUNTIME_ARTIFACT_NAMES or part.endswith(".egg-info") for part in relative.parts)


def _manifest_failures(root: Path) -> list[str]:
    manifest = root / "SHA256SUMS.txt"
    if not manifest.is_file():
        return ["SHA256SUMS.txt is missing."]
    failures: list[str] = []
    listed: set[str] = set()
    for line_number, raw in enumerate(manifest.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        try:
            expected, relative = raw.split("  ", 1)
        except ValueError:
            failures.append(f"Malformed SHA256SUMS.txt line {line_number}.")
            continue
        if not re.fullmatch(r"[0-9a-f]{64}", expected):
            failures.append(f"Invalid SHA-256 value on manifest line {line_number}.")
            continue
        if relative.startswith("/") or ".." in Path(relative).parts:
            failures.append(f"Unsafe manifest path on line {line_number}: {relative}")
            continue
        if relative in listed:
            failures.append(f"Duplicate manifest entry: {relative}")
            continue
        listed.add(relative)
        path = root / relative
        if not path.is_file():
            failures.append(f"Manifest file is missing: {relative}")
            continue
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != expected:
            failures.append(f"Checksum mismatch: {relative}")

    expected_files = {
        str(path.relative_to(root))
        for path in root.rglob("*")
        if path.is_file()
        and path.name not in {"SHA256SUMS.txt", "OpenAI_API_Key"}
        and ".git" not in path.relative_to(root).parts
        and not _runtime_artifact_path(path.relative_to(root))
    }
    for relative in sorted(expected_files - listed):
        failures.append(f"Packaged file is missing from SHA256SUMS.txt: {relative}")
    for relative in sorted(listed - expected_files):
        failures.append(f"SHA256SUMS.txt lists an excluded or unexpected file: {relative}")
    return failures


def _private_mode(path: Path) -> tuple[bool, str]:
    try:
        mode = stat.S_IMODE(path.stat().st_mode)
    except OSError as exc:
        return False, str(exc)
    return not bool(mode & 0o077), oct(mode)


def _safe_command(command: list[str], timeout: int = 5) -> str:
    try:
        result = subprocess.run(
            command,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"unavailable ({exc.__class__.__name__})"
    return " ".join(result.stdout.strip().split())[:3000] or f"exit {result.returncode}"


def _write_diagnostics(root: Path, failures: list[str], warnings: list[str]) -> Path:
    directory = ensure_private_directory(data_directory() / "diagnostics")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = directory / f"Patent_Braker_diagnostics_{stamp}.txt"
    lines = [
        f"{APP_NAME} {APP_VERSION} privacy-safe diagnostics",
        f"Generated UTC: {datetime.now(timezone.utc).isoformat()}",
        f"Project folder: {root}",
        f"Platform: {platform.platform()}",
        f"Architecture: {platform.machine()}",
        f"Python: {platform.python_version()}",
        f"Virtualization: {_safe_command(['systemd-detect-virt']) if shutil.which('systemd-detect-virt') else 'unavailable'}",
        f"Kernel: {_safe_command(['uname', '-a'])}",
        f"Desktop session: {os.getenv('XDG_SESSION_TYPE', '(unset)')}",
        f"Default browser helper: {'xdg-open' if shutil.which('xdg-open') else 'not found'}",
        "",
        "Verification failures:",
        *(f"  - {item}" for item in failures),
        "  none" if not failures else "",
        "",
        "Verification warnings:",
        *(f"  - {item}" for item in warnings),
        "  none" if not warnings else "",
        "",
        "Privacy statement: this report excludes API-key contents, patent URLs, patent claims, prompts, model responses, sessions, cookies, request headers, and authentication tokens.",
    ]
    atomic_write_text(target, "\n".join(line for line in lines if line != "") + "\n", mode=0o600)
    return target


def _check_release_tree(root: Path, *, strict_packaging: bool = False) -> list[str]:
    """Validate required release content without penalizing normal deployment files.

    A target installation legitimately contains ``.venv`` and may contain Python
    caches. The customer-facing verifier therefore ignores those runtime
    artifacts. Release packaging uses ``strict_packaging=True`` after cleaning
    the source tree, which rejects them along with build and egg-info metadata.
    """

    failures: list[str] = []
    for relative in REQUIRED_FILES:
        if not (root / relative).is_file():
            failures.append(f"Required release file is missing: {relative}")

    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if ".git" in relative.parts:
            failures.append(f"Version-control metadata must not be packaged: {relative}")
            continue
        if strict_packaging and _runtime_artifact_path(relative):
            failures.append(f"Development/runtime artifact must not be packaged: {relative}")
            continue
        if strict_packaging and path.is_file() and path.suffix in {".pyc", ".pyo", ".log"}:
            failures.append(f"Generated file must not be packaged: {relative}")

    requirements_text = (root / "requirements.txt").read_text(encoding="utf-8", errors="replace")
    pyproject_text = (root / "pyproject.toml").read_text(encoding="utf-8", errors="replace")
    runtime_source = "\n".join(
        path.read_text(encoding="utf-8", errors="replace")
        for path in sorted((root / "patent_braker").rglob("*.py"))
        if path.name != "verify.py" and not _runtime_artifact_path(path.relative_to(root))
    )
    for term in FORBIDDEN_RUNTIME_TERMS:
        if term.casefold() in requirements_text.casefold() or term.casefold() in pyproject_text.casefold():
            failures.append(f"Removed graphics runtime unexpectedly appears in dependency metadata: {term}")
        if term.casefold() in runtime_source.casefold():
            failures.append(f"Removed graphics runtime unexpectedly appears in Python source: {term}")
    return failures


def _parser_smoke() -> list[str]:
    failures: list[str] = []
    google_like = """
    <html><head><meta name="citation_title" content="Example optical system">
    <meta name="citation_patent_publication_number" content="US1234567A1"></head><body>
    <section itemprop="claims">
      <div class="claim"><div class="claim-num">1.</div>
        <div class="claim-text">A system comprising:</div>
        <div class="claim-text">an emitter configured to emit a pulse;</div>
        <div class="claim-text">a detector configured to receive a reflection; and</div>
        <div class="claim-text">a processor configured to determine distance from elapsed time.</div>
      </div>
      <div class="claim"><div class="claim-num">2.</div>
        <div class="claim-text">The system of claim 1, wherein the pulse is coded.</div>
      </div>
    </section><h2>References Cited</h2><p>Not claim text.</p></body></html>
    """
    justia_like = """
    <html><head><title>Example Patent | Justia</title></head><body>
      <h2>Claims</h2>
      <div class="claims">
        <p>1. A controller comprising:</p>
        <p>a memory storing instructions;</p>
        <p>a processor executing the instructions to produce an output.</p>
        <p>2. The controller of claim 1, wherein the output is encrypted.</p>
      </div>
      <h2>Patent Citations</h2><p>3. This must not be parsed as a claim.</p>
    </body></html>
    """
    design_like = """
    <html><head><title>Design patent</title></head><body><h2>Claim</h2>
    <div class="claims">The ornamental design for a display panel, as shown and described.</div>
    </body></html>
    """
    try:
        document = parse_patent_html(google_like, "https://patents.google.com/patent/US1234567A1/en")
        if [item.number for item in document.claims] != [1, 2]:
            failures.append("Google-like parser smoke did not reconstruct exactly claims 1 and 2.")
        if "determine distance from elapsed time" not in document.claims[0].text:
            failures.append("Google-like parser smoke dropped a continuation paragraph from claim 1.")
        if document.claims[1].dependent_on != (1,):
            failures.append("Dependent-claim reference extraction failed in the Google-like fixture.")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"Google-like parser smoke failed: {exc.__class__.__name__}: {exc}")

    try:
        document = parse_patent_html(justia_like, "https://patents.justia.com/patent/example")
        if [item.number for item in document.claims] != [1, 2]:
            failures.append("Justia-like parser smoke did not reconstruct exactly claims 1 and 2.")
        if "a processor executing" not in document.claims[0].text:
            failures.append("Justia-like parser smoke dropped a continuation paragraph from claim 1.")
        if any("Patent Citations" in item.text or item.number == 3 for item in document.claims):
            failures.append("Justia-like parser crossed the claims-section boundary.")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"Justia-like parser smoke failed: {exc.__class__.__name__}: {exc}")

    try:
        document = parse_patent_html(design_like, "https://patents.google.com/patent/USD123456S1/en")
        if len(document.claims) != 1 or "ornamental design" not in document.claims[0].text.casefold():
            failures.append("Single-claim design-patent fallback did not reconstruct the claim.")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"Design-patent parser smoke failed: {exc.__class__.__name__}: {exc}")
    return failures


def _request_json(opener: urllib.request.OpenerDirector, request: urllib.request.Request, timeout: float = 8.0) -> dict:
    with opener.open(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Local API did not return a JSON object.")
        return payload


def _local_service_smoke() -> list[str]:
    failures: list[str] = []
    settings = AppSettings(autosave_sessions=False)
    server = None
    thread = None
    previous_data_home = os.environ.get("XDG_DATA_HOME")
    temporary_data = tempfile.TemporaryDirectory(prefix="patent-braker-verify-")
    os.environ["XDG_DATA_HOME"] = temporary_data.name
    try:
        server, bootstrap = create_server(settings=settings)
        port = int(server.server_address[1])
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        jar = http.cookiejar.CookieJar()
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

        with opener.open(bootstrap, timeout=8) as response:
            index = response.read().decode("utf-8")
            if response.status != 200 or "Patent Braker" not in index or "__CSRF_TOKEN__" in index:
                failures.append("Authenticated local UI bootstrap did not return the initialized application shell.")

        status = _request_json(opener, urllib.request.Request(f"http://127.0.0.1:{port}/api/status"))
        if status.get("version") != APP_VERSION or status.get("graphics_dependency") != "none":
            failures.append("Local status endpoint did not report the expected version and graphics-independent architecture.")

        with opener.open(f"http://127.0.0.1:{port}/assets/app.css", timeout=8) as response:
            css = response.read().decode("utf-8")
            if response.status != 200 or "@media" not in css or "--atomic" not in css:
                failures.append("Responsive CSS asset failed the local-service smoke check.")

        demo_request = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/cases/demo",
            data=b"{}",
            method="POST",
            headers={
                "Content-Type": "application/json",
                "X-Patent-Braker-CSRF": server.context.csrf_token,
            },
        )
        demo = _request_json(opener, demo_request)
        case_id = str(demo.get("case_id", ""))
        if not case_id:
            failures.append("Offline demo endpoint did not create a case.")
        else:
            case = _request_json(opener, urllib.request.Request(f"http://127.0.0.1:{port}/api/cases/{case_id}"))
            if not case.get("claim_text") or not case.get("analysis"):
                failures.append("Offline demo case did not expose a claim and analysis.")
            counts = case.get("counts", {}) if isinstance(case, dict) else {}
            for key in ("workstreams", "candidates", "assemblies", "prior_art_reports", "filing_versions"):
                if int(counts.get(key, 0) or 0) < 1:
                    failures.append(f"Offline demo did not expose the production workspace: {key}.")
            components = []
            analysis = case.get("analysis") if isinstance(case, dict) else None
            if isinstance(analysis, dict):
                components = list(analysis.get("components") or []) + list(analysis.get("broad_components") or [])
            granular = any(item.get("granularity") == "granular" for item in components if isinstance(item, dict))
            broad = any(item.get("granularity") == "broad" for item in components if isinstance(item, dict))
            if not granular or not broad:
                failures.append("Offline demo did not expose both atomic and broad design levers.")
            with opener.open(f"http://127.0.0.1:{port}/api/cases/{case_id}/export.json", timeout=8) as response:
                exported = json.loads(response.read().decode("utf-8"))
                exported_case = exported.get("exported_case", {}) if isinstance(exported, dict) else {}
                if not isinstance(exported_case, dict) or exported_case.get("id") != case_id:
                    failures.append("JSON export did not contain the requested demo case.")

            # Persist one synthetic project in an isolated temporary XDG home,
            # then exercise the authenticated, CSRF-protected cleanup endpoint.
            snapshot = server.context.cases.snapshot(case_id)
            saved_path = save_project_session(
                snapshot.to_persisted(),
                claim_text=snapshot.claim_text,
                target=sessions_directory() / "verification-project.json",
            )
            preserved = sessions_directory() / "preserve-verification.txt"
            preserved.write_text("preserve", encoding="utf-8")
            recent = _request_json(opener, urllib.request.Request(f"http://127.0.0.1:{port}/api/recent-sessions"))
            if not any(item.get("filename") == saved_path.name for item in recent.get("sessions", [])):
                failures.append("Recent-project endpoint did not expose the isolated verification project.")
            clear_request = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/recent-sessions/clear",
                data=b"{}",
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "X-Patent-Braker-CSRF": server.context.csrf_token,
                },
            )
            cleared = _request_json(opener, clear_request)
            if int(cleared.get("removed_count", 0) or 0) != 1 or saved_path.exists() or not preserved.exists():
                failures.append("Recent-project cleanup did not remove exactly the saved project while preserving other local files.")

        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        connection.request("GET", "/health", headers={"Host": "malicious.example"})
        response = connection.getresponse()
        response.read()
        connection.close()
        if response.status != 400:
            failures.append("The localhost service accepted an invalid Host header.")

        unauthenticated = urllib.request.build_opener(urllib.request.HTTPHandler())
        try:
            unauthenticated.open(f"http://127.0.0.1:{port}/api/status", timeout=5)
            failures.append("The local API accepted a request without the authenticated cookie.")
        except urllib.error.HTTPError as exc:
            if exc.code != 401:
                failures.append(f"Unauthenticated local API returned {exc.code}, expected 401.")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"Private localhost service smoke failed: {exc.__class__.__name__}: {exc}")
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
            server.context.jobs.shutdown()
        if thread is not None:
            thread.join(timeout=3)
        if previous_data_home is None:
            os.environ.pop("XDG_DATA_HOME", None)
        else:
            os.environ["XDG_DATA_HOME"] = previous_data_home
        temporary_data.cleanup()
    return failures


def _ui_contract(root: Path) -> list[str]:
    failures: list[str] = []
    html_text = (root / "patent_braker/web/index.html").read_text(encoding="utf-8")
    css = (root / "patent_braker/web/app.css").read_text(encoding="utf-8")
    javascript = (root / "patent_braker/web/app.js").read_text(encoding="utf-8")
    required_copy = (
        "What would you like to accomplish?",
        "Open",
        "Choose",
        "Compare",
        "Paste claim text instead",
        "Try the offline demo",
        "Select everything you want to change",
        "Create design plan",
        "Design plans",
        "Candidate history",
        "Strategic Patent Intelligence",
        "Prior-art discovery",
        "Patentability & Filing-Readiness",
        "Clear recent projects?",
    )
    for phrase in required_copy:
        if phrase not in javascript and phrase not in html_text:
            failures.append(f"Required guided-interface copy is missing: {phrase}")
    for selector in ("@media", "overflow-x: hidden", "min-width: 0", "text-wrap: balance"):
        if selector not in css:
            failures.append(f"Responsive visual contract is missing CSS safeguard: {selector}")
    for color in ("#123d6a", "#70dcf2", "#ffd45b", "#197243", "#1768c4"):
        if color not in css.casefold():
            failures.append(f"Visual semantic color is missing from the stylesheet: {color}")
    if ".workflow-step" not in css or "grid-template-columns" not in css:
        failures.append("The guided workflow lacks a responsive structural rule.")
    for safeguard in (
        ".mode-switch { grid-template-columns: 1fr; }",
        ".tab-row",
        ".skip-link:focus-visible",
        "@media (max-width: 430px)",
        "@media (max-width: 280px)",
        ".cleanup-summary",
    ):
        if safeguard not in css:
            failures.append(f"The minimal responsive/accessibility contract is missing: {safeguard}")
    if "innerHTML" in javascript:
        failures.append("The interface uses innerHTML; untrusted patent/model text must be inserted through text nodes only.")
    if "eval(" in javascript or "new Function" in javascript:
        failures.append("The interface contains dynamic code execution.")
    if "autofocus" in html_text.casefold():
        failures.append("The static page uses autofocus, which can create unwanted mobile/high-DPI viewport shifts.")
    return failures


def verify(*, api_test: bool = False, ui_test: bool = False, diagnostics: bool = False) -> int:
    started = time.monotonic()
    failures: list[str] = []
    warnings: list[str] = []
    root = project_root()

    print(f"{APP_NAME} {APP_VERSION} verification", flush=True)
    print("  Typical local verification: 3–25 seconds", flush=True)
    print(f"  Project folder: {root}", flush=True)
    print(f"  Operating system: {platform.platform()}", flush=True)
    print(f"  Architecture: {platform.machine()}", flush=True)
    print(f"  Python: {platform.python_version()}", flush=True)

    if sys.version_info < MINIMUM_PYTHON:
        failures.append(f"Python {MINIMUM_PYTHON[0]}.{MINIMUM_PYTHON[1]} or newer is required.")
    else:
        print("  ✓ Python version is supported", flush=True)

    if root.name != "Patent_Braker":
        warnings.append(f"The recommended extracted folder name is Patent_Braker; current name is {root.name!r}.")

    try:
        expected = _requirements(root)
    except (OSError, ValueError) as exc:
        failures.append(str(exc))
        expected = {}
    for module, label in IMPORTS.items():
        try:
            importlib.import_module(module)
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{label} import failed: {exc.__class__.__name__}: {exc}")
            print(f"  ✗ {label}: import failed", flush=True)
        else:
            print(f"  ✓ {label}: import succeeded", flush=True)

    for distribution, expected_version in expected.items():
        actual = _version(distribution)
        if actual != expected_version:
            failures.append(f"{distribution} must be {expected_version}; found {actual}.")
    if expected and not any(_version(name) != version for name, version in expected.items()):
        print(f"  ✓ Exact dependency set: {len(expected)} distributions match", flush=True)

    tree_issues = _check_release_tree(root)
    failures.extend(tree_issues)
    if not tree_issues:
        print("  ✓ Release tree: required files present; no removed Qt/WebEngine runtime", flush=True)

    manifest_issues = _manifest_failures(root)
    failures.extend(manifest_issues)
    if not manifest_issues:
        print("  ✓ Release manifest: packaged files match SHA256SUMS.txt", flush=True)

    parser_issues = _parser_smoke()
    failures.extend(parser_issues)
    if not parser_issues:
        print("  ✓ Claim reconstruction: Google-like, Justia-like, dependency, boundary, and design-claim fixtures", flush=True)

    service_issues = _local_service_smoke()
    failures.extend(service_issues)
    if not service_issues:
        print("  ✓ Private localhost service: authentication, CSRF, Host protection, assets, demo, and export", flush=True)

    contract_issues = _ui_contract(root)
    failures.extend(contract_issues)
    if not contract_issues:
        print("  ✓ Responsive UI contract: guided copy, safe DOM insertion, semantic colors, and overflow guards", flush=True)

    for directory, label in (
        (settings_directory(), "private settings directory"),
        (data_directory(), "private data directory"),
        (sessions_directory(), "private sessions directory"),
        (log_directory(), "private log directory"),
    ):
        ok, mode = _private_mode(directory)
        if ok:
            print(f"  ✓ {label}: {mode}", flush=True)
        else:
            failures.append(f"{label} is not owner-private: {directory} ({mode})")

    key_path = key_file_path()
    if not key_path.exists():
        failures.append(f"OpenAI_API_Key is missing: {key_path}")
    else:
        ok, mode = _private_mode(key_path)
        if not ok:
            failures.append(f"OpenAI_API_Key permissions are too broad ({mode}); run chmod 600 OpenAI_API_Key.")
        try:
            load_api_key()
        except ConfigurationError as exc:
            if api_test:
                failures.append(str(exc))
            else:
                warnings.append("OpenAI_API_Key is not configured yet. The offline demo works, but AI actions require a valid key.")
        else:
            print(f"  ✓ API key file: configured and owner-private ({mode}); key contents were not displayed", flush=True)

    if ui_test:
        node = shutil.which("node")
        if node:
            result = subprocess.run(
                [node, "--check", str(root / "patent_braker/web/app.js")],
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=15,
            )
            if result.returncode:
                failures.append("JavaScript syntax verification failed: " + " ".join(result.stdout.split())[:2000])
            else:
                print("  ✓ JavaScript syntax: Node.js accepted app.js", flush=True)
        else:
            warnings.append("Node.js is not installed; the Python/local-service UI checks ran, but Node syntax verification was skipped.")

    if api_test and not any("API key" in item for item in failures):
        settings = load_settings()
        print(f"\nLive OpenAI check — model {settings.model}", flush=True)
        print(f"  Typical duration: 5–45 seconds; hard network timeout: {settings.timeout_seconds} seconds", flush=True)
        api_started = time.monotonic()
        try:
            from .ai_service import AIService

            response = AIService(settings).test_connection()
        except Exception as exc:  # noqa: BLE001
            failures.append(f"API test failed: {exc}")
            print(f"  ✗ OpenAI API after {_duration(time.monotonic() - api_started)}: {exc}", flush=True)
        else:
            print(f"  ✓ OpenAI API in {_duration(time.monotonic() - api_started)}: {response}", flush=True)

    if warnings:
        print("\nWarnings:", flush=True)
        for warning in warnings:
            print(f"  - {warning}", flush=True)

    if diagnostics:
        diagnostics_path = _write_diagnostics(root, failures, warnings)
        print(f"\nPrivacy-safe diagnostics written to: {diagnostics_path}", flush=True)

    elapsed = _duration(time.monotonic() - started)
    if failures:
        print(f"\nVerification failed after {elapsed}:", flush=True)
        for failure in failures:
            print(f"  - {failure}", flush=True)
        print("\nRepair command: ./run_patent_braker.sh --repair", flush=True)
        return 1

    print(f"\n✓ All requested checks passed in {elapsed}.", flush=True)
    if not api_test:
        print("  Optional live API check: ./verify_installation.sh --api", flush=True)
    print("  Offline visual walkthrough: launch Patent Braker, then choose ‘Try the offline demo’. ", flush=True)
    return 0


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Verify {APP_NAME} installation")
    parser.add_argument("--api", action="store_true", help="Also make one small live OpenAI API request")
    parser.add_argument("--ui", action="store_true", help="Also run JavaScript syntax and expanded UI contract checks")
    parser.add_argument("--diagnostics", action="store_true", help="Write a privacy-safe verification report")
    args = parser.parse_args(list(argv) if argv is not None else None)
    return verify(api_test=args.api, ui_test=args.ui, diagnostics=args.diagnostics)


if __name__ == "__main__":
    raise SystemExit(main())
