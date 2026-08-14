"""Bounded, owner-private, versioned JSON persistence.

Version 3 stores the complete project history: claim analysis, workstreams,
candidates, assemblies, strategic reports, prior-art reports, and filing-package
versions. Legacy v1/v2 files remain readable and are migrated by :mod:`state`.
"""

from __future__ import annotations

import hashlib
import json
import stat
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import sessions_directory
from .constants import MAX_CLAIM_CHARACTERS, MAX_PROPOSALS_PER_COMPONENT, MAX_SESSION_BYTES
from .schemas import ClaimAnalysis, WorkaroundProposal
from .secure_io import atomic_write_text
from .text_utils import claim_number_hint, normalize_patent_url, validate_claim_text

FORMAT_VERSION = 3
SUPPORTED_FORMAT_VERSIONS = {1, 2, FORMAT_VERSION}


def _session_name(claim_text: str) -> str:
    claim_number = claim_number_hint(claim_text) or "claim"
    digest = hashlib.sha256(claim_text.encode("utf-8")).hexdigest()[:10]
    return f"{claim_number}_{digest}.json"


def session_path(claim_text: str) -> Path:
    return sessions_directory() / _session_name(claim_text)


def _safe_source_url(value: object) -> str:
    if not isinstance(value, str) or len(value) > 8_000:
        return ""
    candidate = value.strip()
    if not candidate:
        return ""
    if candidate.startswith(("http://", "https://")):
        try:
            return normalize_patent_url(candidate)
        except ValueError:
            return ""
    # "manual" and similarly short provenance labels are retained for legacy
    # sessions but never used as network locations.
    return candidate[:512]


def _read_raw(path: Path) -> dict[str, Any]:
    target = path.expanduser()
    try:
        metadata = target.lstat()
        if not stat.S_ISREG(metadata.st_mode):
            raise ValueError("The selected project must be a regular file; symbolic links and special files are not accepted.")
        if metadata.st_size > MAX_SESSION_BYTES:
            raise ValueError("The selected project exceeds the supported size limit.")
        raw = json.loads(target.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"The project could not be read: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"The project is not valid JSON: {exc}") from exc
    if not isinstance(raw, dict) or raw.get("format_version") not in SUPPORTED_FORMAT_VERSIONS:
        raise ValueError("Unsupported Patent Braker project format.")
    return raw


def save_project_session(
    payload: dict[str, Any],
    *,
    claim_text: str,
    target: Path | None = None,
) -> Path:
    """Persist one already-validated project payload with an atomic owner-only write."""

    claim_text = validate_claim_text(claim_text)
    if not isinstance(payload, dict):
        raise ValueError("The project payload must be a JSON object.")
    bounded = dict(payload)
    bounded["format_version"] = FORMAT_VERSION
    bounded["saved_at"] = datetime.now(timezone.utc).isoformat()
    bounded["claim_text"] = claim_text
    path = (target or session_path(claim_text)).expanduser()
    serialized = json.dumps(bounded, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    size = len(serialized.encode("utf-8"))
    if size > MAX_SESSION_BYTES:
        raise ValueError(
            f"The project is {size / 1_000_000:.1f} MB and exceeds the "
            f"{MAX_SESSION_BYTES / 1_000_000:.1f} MB safety limit. Archive or export older work before continuing."
        )
    atomic_write_text(path, serialized, mode=0o600)
    return path


def load_project_session(path: Path) -> dict[str, Any]:
    """Load a bounded JSON object without executing or importing untrusted content."""

    raw = _read_raw(path)
    claim_text = raw.get("claim_text", "")
    if not isinstance(claim_text, str) or not claim_text.strip() or len(claim_text) > MAX_CLAIM_CHARACTERS:
        raise ValueError("The project contains invalid or oversized claim text.")
    raw = dict(raw)
    raw["claim_text"] = validate_claim_text(claim_text)
    raw["source_url"] = _safe_source_url(raw.get("source_url", ""))
    return raw


# ---------------------------------------------------------------------------
# Legacy compatibility API used by older tests and older saved sessions.
# ---------------------------------------------------------------------------

def _bounded_legacy_payload(
    claim_text: str,
    source_url: str,
    analysis: ClaimAnalysis | None,
    proposals_by_component: dict[int, list[WorkaroundProposal]],
) -> dict[str, Any]:
    claim_text = validate_claim_text(claim_text)
    bounded: dict[str, list[dict[str, Any]]] = {}
    for component_id, proposals in list(proposals_by_component.items())[:500]:
        if not isinstance(component_id, int) or component_id <= 0 or not isinstance(proposals, list):
            continue
        bounded[str(component_id)] = [
            proposal.model_dump(mode="json")
            for proposal in proposals[-MAX_PROPOSALS_PER_COMPONENT:]
            if isinstance(proposal, WorkaroundProposal)
        ]
    return {
        "source_url": _safe_source_url(source_url),
        "claim_text": claim_text,
        "analysis": analysis.model_dump(mode="json") if isinstance(analysis, ClaimAnalysis) else None,
        "proposals_by_component": bounded,
        "explanations": {},
        "candidate_explanations": {},
        "workstreams": {},
        "candidates": {},
        "assemblies": {},
        "strategic_reports": {},
        "prior_art_reports": {},
        "filing_packages": {},
        "activity": [],
    }


def save_session(
    claim_text: str,
    source_url: str,
    analysis: ClaimAnalysis | None,
    proposals_by_component: dict[int, list[WorkaroundProposal]],
    target: Path | None = None,
) -> Path:
    payload = _bounded_legacy_payload(claim_text, source_url, analysis, proposals_by_component)
    return save_project_session(payload, claim_text=claim_text, target=target)


def load_session(path: Path) -> tuple[str, str, ClaimAnalysis | None, dict[int, list[WorkaroundProposal]]]:
    """Load a v1/v2/v3 project and expose the legacy four-value view."""

    raw = load_project_session(path)
    claim_text = raw["claim_text"]
    source_url = raw.get("source_url", "")

    analysis_raw = raw.get("analysis")
    analysis: ClaimAnalysis | None = None
    if isinstance(analysis_raw, dict):
        try:
            analysis = ClaimAnalysis.model_validate(analysis_raw).normalize_all_ids()
        except Exception as exc:
            raise ValueError("The project contains an invalid claim analysis.") from exc

    proposals: dict[int, list[WorkaroundProposal]] = {}
    proposal_raw = raw.get("proposals_by_component", {})
    if isinstance(proposal_raw, dict):
        for key, values in list(proposal_raw.items())[:500]:
            try:
                component_id = int(key)
            except (TypeError, ValueError):
                continue
            if component_id <= 0 or not isinstance(values, list):
                continue
            bucket: list[WorkaroundProposal] = []
            for value in values[-MAX_PROPOSALS_PER_COMPONENT:]:
                if not isinstance(value, dict):
                    continue
                try:
                    bucket.append(WorkaroundProposal.model_validate(value))
                except Exception:
                    continue
            proposals[component_id] = bucket
    return claim_text, str(source_url), analysis, proposals
