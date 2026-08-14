#!/usr/bin/env python3
"""Portable structural validator for the Patent Braker documentation tree."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import struct
import sys
from pathlib import Path


NUMBERED_DOCUMENTS = {
    *(f"{number:02d}_{name}.md" for number, name in (
        (0, "EXECUTIVE_SUMMARY"),
        (1, "PRODUCT_REQUIREMENTS_DOCUMENT"),
        (2, "USER_GUIDE_COMPLETE"),
        (3, "UI_UX_PRODUCT_DESIGN_SPEC"),
        (4, "SYSTEM_ARCHITECTURE"),
        (5, "DEVELOPER_SETUP_AND_CODEBASE_GUIDE"),
        (6, "SDK_AND_INTEGRATION_GUIDE"),
        (7, "LOCAL_HTTP_API_REFERENCE"),
        (8, "DATA_MODEL_AND_PERSISTENCE_REFERENCE"),
        (9, "AI_SYSTEM_AND_INTERNAL_PROMPT_REFERENCE"),
        (10, "PATENT_FETCHING_AND_CLAIM_PARSING"),
        (11, "WORKSTREAM_HISTORY_ASSEMBLY_LOGIC"),
        (12, "STRATEGIC_INTELLIGENCE_PRIOR_ART_FILING"),
        (13, "SECURITY_PRIVACY_THREAT_MODEL"),
        (14, "INSTALLATION_DEPLOYMENT_OPERATIONS"),
        (15, "TESTING_QA_VALIDATION"),
        (16, "TROUBLESHOOTING_SUPPORT_RUNBOOK"),
        (17, "BACKUP_MIGRATION_DATA_RECOVERY"),
        (18, "COMMERCIAL_PILOT_AND_PRODUCTIZATION"),
        (19, "GLOSSARY"),
        (20, "FILE_BY_FILE_CODE_WALKTHROUGH"),
        (21, "RELEASE_PACKAGING_CHECKLIST"),
        (22, "ENGINEERING_DECISION_RECORD"),
        (23, "PRODUCT_EVOLUTION_AND_DECISION_LOG"),
        (24, "REBUILD_FROM_SCRATCH_BLUEPRINT"),
        (25, "MAINTAINER_ONBOARDING_GUIDE"),
        (26, "REQUIREMENTS_TRACEABILITY_MATRIX"),
        (27, "KNOWN_LIMITATIONS_AND_PROFESSIONAL_BOUNDARIES"),
        (28, "CUSTOMER_ONBOARDING_PLAYBOOK"),
        (29, "ADMIN_AND_MAINTENANCE_COMMANDS"),
        (30, "API_AND_SDK_EXAMPLES"),
        (31, "OPENAI_CONFIGURATION_AND_MODEL_BEHAVIOR"),
        (32, "ACCESSIBILITY_AND_RESPONSIVE_DESIGN"),
        (33, "SUPPORT_ESCALATION_CHECKLIST"),
        (34, "PRIVACY_DATA_FLOW_MAP"),
        (35, "SOURCE_SCHEMA_AND_TEST_CATALOG"),
        (36, "INTERNAL_PROMPT_AND_SCHEMA_FIELD_CATALOG"),
        (37, "ERROR_FAILURE_AND_RECOVERY_CATALOG"),
        (38, "LIMITS_DEFAULTS_AND_CAPACITY_REFERENCE"),
        (39, "CHANGE_MANAGEMENT_AND_VERSIONING"),
        (40, "BUILD_RELEASE_AND_DOCUMENTATION_AUTOMATION"),
        (41, "DOCUMENTATION_MAINTENANCE_GUIDE"),
        (42, "DEPENDENCY_LICENSE_AND_SUPPLY_CHAIN_REFERENCE"),
        (43, "PROJECT_FILE_FORMAT_AND_EXAMPLES"),
        (44, "BACKGROUND_JOB_LIFECYCLE_REFERENCE"),
        (45, "PATENT_ATTORNEY_WORKFLOW_GUIDE"),
        (46, "R_AND_D_TEAM_WORKFLOW_GUIDE"),
        (47, "DEMO_SALES_ENGINEERING_GUIDE"),
        (48, "COMPLIANCE_AND_PROCUREMENT_QUESTIONNAIRE"),
        (49, "DISASTER_RECOVERY_EXERCISES"),
        (50, "FREQUENTLY_ASKED_QUESTIONS"),
    ))
}

REQUIRED_DOC_FILES = NUMBERED_DOCUMENTS | {
    "README.md",
    "START_HERE.md",
    "DOCUMENTATION_INDEX.md",
    "ENGINEERING_REFERENCES.md",
    "REPOSITORY_PACKAGING_GUIDE.md",
    "REPOSITORY_VALIDATION_REPORT.md",
    "RELEASE_SIGNOFF_CHECKLIST.md",
}

REQUIRED_REPO_FILES = {
    "README.md",
    "LICENSE",
    "SECURITY.md",
    "PRIVACY.md",
    "CONTRIBUTING.md",
    "pyproject.toml",
    "requirements.txt",
    "requirements-dev.txt",
    "OpenAI_API_Key.example",
    "run_patent_braker.sh",
    "verify_installation.sh",
    "patent_braker/web/app.js",
    "tests/test_production_workflows.py",
}

MARKDOWN_LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
HTML_LINK = re.compile(r"\b(?:src|href)=[\"']([^\"']+)[\"']", re.IGNORECASE)
SECRET_PATTERNS = {
    "credential-like API token": re.compile(r"\bsk-[A-Za-z0-9_-]{32,}\b"),
    "private-key block": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}
TEXT_SUFFIXES = {
    ".css", ".csv", ".html", ".js", ".json", ".md", ".mmd", ".py",
    ".sh", ".svg", ".toml", ".txt", ".yaml", ".yml",
}


class Validator:
    def __init__(self) -> None:
        self.checks = 0
        self.failures: list[str] = []
        self.warnings: list[str] = []

    def check(self, condition: bool, message: str) -> None:
        self.checks += 1
        if not condition:
            self.failures.append(message)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _strip_fenced_blocks(text: str) -> str:
    visible: list[str] = []
    marker: str | None = None
    for line in text.splitlines():
        match = re.match(r"^\s*(```+|~~~+)", line)
        if match:
            current = match.group(1)[0]
            if marker is None:
                marker = current
            elif marker == current:
                marker = None
            continue
        if marker is None:
            visible.append(line)
    return "\n".join(visible)


def _balanced_fences(text: str) -> bool:
    active: str | None = None
    for line in text.splitlines():
        match = re.match(r"^\s*(```+|~~~+)", line)
        if not match:
            continue
        current = match.group(1)[0]
        if active is None:
            active = current
        elif active == current:
            active = None
    return active is None


def _local_target(source: Path, raw: str) -> Path | None:
    target = raw.strip()
    if not target:
        return None
    if target.startswith("<") and target.endswith(">"):
        target = target[1:-1]
    if " " in target and not target.startswith(("http://", "https://")):
        target = target.split(" ", 1)[0]
    target = target.split("#", 1)[0]
    if not target or target.startswith(("#", "http://", "https://", "mailto:", "data:")):
        return None
    if target.startswith("/"):
        return Path(target)
    return (source.parent / target).resolve()


def _validate_links(validator: Validator, repo: Path, documents: list[Path]) -> None:
    repo_resolved = repo.resolve()
    for document in documents:
        text = _strip_fenced_blocks(document.read_text(encoding="utf-8"))
        for raw in [*MARKDOWN_LINK.findall(text), *HTML_LINK.findall(text)]:
            target = _local_target(document, raw)
            if target is None:
                continue
            validator.check(not target.is_absolute() or target.is_relative_to(repo_resolved),
                            f"link escapes repository: {document.relative_to(repo)} -> {raw}")
            if target.is_relative_to(repo_resolved):
                validator.check(target.exists(),
                                f"broken local link: {document.relative_to(repo)} -> {raw}")


def _png_dimensions(path: Path) -> tuple[int, int] | None:
    with path.open("rb") as handle:
        header = handle.read(24)
    if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", header[16:24])


def _validate_manifest(validator: Validator, base: Path, manifest: Path) -> None:
    if not manifest.exists():
        validator.warnings.append(f"manifest not present: {manifest}")
        return
    listed: set[str] = set()
    for line_number, raw in enumerate(manifest.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", raw)
        validator.check(match is not None, f"malformed manifest line {manifest}:{line_number}")
        if match is None:
            continue
        expected, relative = match.groups()
        path_parts = Path(relative).parts
        validator.check(not relative.startswith("/") and ".." not in path_parts,
                        f"unsafe manifest path {manifest}:{line_number}: {relative}")
        validator.check(relative not in listed, f"duplicate manifest entry: {manifest}: {relative}")
        listed.add(relative)
        target = base / relative
        validator.check(target.is_file(), f"manifest target missing: {manifest}: {relative}")
        if target.is_file():
            validator.check(_sha256(target) == expected,
                            f"manifest checksum mismatch: {manifest}: {relative}")


def validate(root: Path) -> Validator:
    validator = Validator()
    root = root.resolve()
    repo = root.parent

    validator.check(root.is_dir(), f"documentation root is not a directory: {root}")
    validator.check(repo.name == "Patent_Braker", f"repository root should be named Patent_Braker: {repo}")

    for relative in sorted(REQUIRED_DOC_FILES):
        validator.check((root / relative).is_file(), f"required documentation file missing: {relative}")
    for relative in sorted(REQUIRED_REPO_FILES):
        validator.check((repo / relative).is_file(), f"required repository file missing: {relative}")

    screenshots = root / "screenshots"
    expected_screenshots = [
        "01-patent-intake-home.png",
        "02-patent-claim-selection.png",
        "03-claim-mapping-live-progress.png",
        "04-claim-map-overview.png",
        "05-claim-map-atomic-details.png",
        "06-claim-map-broad-architecture.png",
        "07-design-plan-criteria-dialog.png",
        "08-design-plan-lever-selector.png",
        "09-candidate-one-generation-progress.png",
        "10-candidate-one-plan-card.png",
        "11-candidate-one-claim-diff.png",
        "12-candidate-one-engineering-review.png",
        "13-candidate-one-risk-review.png",
        "14-candidate-one-clean-claim.png",
        "15-candidate-one-claim-diff-continuation.png",
        "16-candidate-one-comparison-overview.png",
        "17-candidate-one-comparison-analysis.png",
        "18-candidate-one-validation-and-legal-caution.png",
        "19-candidate-one-comparison-local-environment.png",
        "20-candidate-one-comparison-conclusion.png",
        "21-candidate-one-plan-widescreen.png",
        "22-candidate-two-generation-progress.png",
        "23-two-candidate-plan-summary.png",
        "24-candidate-two-claim-diff.png",
        "25-candidate-two-clean-claim.png",
        "26-candidate-two-comparison-overview.png",
        "27-candidate-two-validation-and-risks.png",
        "28-candidate-two-comparison-conclusion.png",
        "29-settings-and-api-configuration.png",
    ]
    actual_screenshots = sorted(path.name for path in screenshots.glob("*.png"))
    validator.check(actual_screenshots == expected_screenshots,
                    "screenshot set does not match the required ordered 01-29 catalog")
    root_readme = (repo / "README.md").read_text(encoding="utf-8") if (repo / "README.md").exists() else ""
    for name in expected_screenshots:
        path = screenshots / name
        validator.check(path.is_file(), f"screenshot missing: {name}")
        if path.is_file():
            dimensions = _png_dimensions(path)
            validator.check(dimensions is not None and dimensions[0] > 0 and dimensions[1] > 0,
                            f"invalid PNG: {name}")
        validator.check(f"docs/screenshots/{name}" in root_readme,
                        f"root README does not reference screenshot: {name}")

    markdown_files = sorted(root.rglob("*.md")) + [
        path for path in (repo / "README.md", repo / "SECURITY.md", repo / "PRIVACY.md", repo / "CONTRIBUTING.md")
        if path.is_file()
    ]
    for path in markdown_files:
        text = path.read_text(encoding="utf-8")
        validator.check(_balanced_fences(text), f"unbalanced fenced block: {path.relative_to(repo)}")
        validator.check("\x00" not in text, f"NUL byte in Markdown: {path.relative_to(repo)}")
    _validate_links(validator, repo, markdown_files)

    for path in sorted(root.rglob("*.json")):
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            validator.check(False, f"invalid JSON {path.relative_to(repo)}: {exc}")
        else:
            validator.check(True, f"valid JSON: {path.relative_to(repo)}")

    for path in sorted(root.rglob("*.csv")):
        try:
            with path.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.reader(handle))
        except (OSError, UnicodeDecodeError, csv.Error) as exc:
            validator.check(False, f"invalid CSV {path.relative_to(repo)}: {exc}")
            continue
        validator.check(bool(rows), f"empty CSV: {path.relative_to(repo)}")
        if rows:
            width = len(rows[0])
            validator.check(width > 0 and all(len(row) == width for row in rows),
                            f"inconsistent CSV row width: {path.relative_to(repo)}")

    diagram_kinds = ("flowchart", "graph", "sequenceDiagram", "stateDiagram", "classDiagram", "erDiagram")
    diagrams = sorted((root / "diagrams").glob("*.mmd"))
    validator.check(len(diagrams) == 10, f"expected 10 Mermaid sources; found {len(diagrams)}")
    for path in diagrams:
        text = path.read_text(encoding="utf-8")
        validator.check(any(kind in text for kind in diagram_kinds),
                        f"unrecognized Mermaid diagram source: {path.relative_to(repo)}")

    openapi = root / "sdk" / "openapi.yaml"
    validator.check(openapi.is_file(), "sdk/openapi.yaml is missing")
    if openapi.is_file():
        validator.check(openapi.read_text(encoding="utf-8").lstrip().startswith("openapi:"),
                        "sdk/openapi.yaml does not begin with an OpenAPI version")

    for path in sorted(repo.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for label, pattern in SECRET_PATTERNS.items():
            validator.check(pattern.search(text) is None,
                            f"{label} detected in {path.relative_to(repo)}")

    _validate_manifest(validator, root, root / "DOCUMENTATION_MANIFEST_SHA256.txt")
    _validate_manifest(validator, repo, repo / "SHA256SUMS.txt")
    return validator


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args(argv)

    validator = validate(args.root)
    print(f"Documentation validation: {validator.checks} checks")
    for warning in validator.warnings:
        print(f"WARNING: {warning}")
    if validator.failures:
        for failure in validator.failures:
            print(f"FAIL: {failure}")
        print(f"Result: {len(validator.failures)} failure(s)")
        return 1
    print("Result: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
