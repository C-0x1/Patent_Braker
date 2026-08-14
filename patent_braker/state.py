"""Thread-safe project state, immutable history, assembly, and persistence."""

from __future__ import annotations

import copy
import logging
import secrets
import stat
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .config import AppSettings, sessions_directory
from .constants import MAX_PROPOSALS_PER_COMPONENT
from .html_render import candidate_claim_text
from .maintenance import clear_recent_projects
from .patent_source import PatentClaim, PatentDocument
from .project_logic import (
    ProjectLogicError,
    build_claim_assembly,
    make_candidate_record,
    new_id,
    resolve_assembly_conflict,
    selected_components,
    utc_now,
)
from .schemas import (
    ActivityEvent,
    CandidateRecord,
    ClaimAnalysis,
    ClaimAssembly,
    ClaimComponent,
    DeepExplanation,
    FilingPackage,
    FilingPackageRecord,
    MultiWorkaroundProposal,
    PriorArtReference,
    PriorArtReport,
    PriorArtReportRecord,
    StrategicIntelligenceReport,
    StrategicReportRecord,
    WorkaroundEdit,
    WorkaroundProposal,
    Workstream,
)
from .session_store import load_project_session, load_session, save_project_session
from .text_utils import claim_number_hint, find_component_spans, validate_claim_text

LOGGER = logging.getLogger(__name__)

MAX_WORKSTREAMS = 200
MAX_CANDIDATES = 2_000
MAX_ASSEMBLIES = 200
MAX_REPORTS = 100
MAX_FILING_VERSIONS = 100
MAX_ACTIVITY_EVENTS = 5_000


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class CaseState:
    id: str
    source_url: str = ""
    patent: PatentDocument | None = None
    claim_text: str = ""
    claim_number: int | None = None
    analysis: ClaimAnalysis | None = None

    # Legacy one-lever history retained for v1-v3 session compatibility.
    proposals_by_component: dict[int, list[WorkaroundProposal]] = field(default_factory=dict)
    explanations: dict[str, DeepExplanation] = field(default_factory=dict)

    # Production project model.
    workstreams: dict[str, Workstream] = field(default_factory=dict)
    candidates: dict[str, CandidateRecord] = field(default_factory=dict)
    assemblies: dict[str, ClaimAssembly] = field(default_factory=dict)
    strategic_reports: dict[str, StrategicReportRecord] = field(default_factory=dict)
    prior_art_reports: dict[str, PriorArtReportRecord] = field(default_factory=dict)
    filing_packages: dict[str, FilingPackageRecord] = field(default_factory=dict)
    activity: list[ActivityEvent] = field(default_factory=list)
    candidate_explanations: dict[str, DeepExplanation] = field(default_factory=dict)

    # Background task pointers are convenience metadata, not the history source.
    analysis_job_id: str = ""
    workaround_job_id: str = ""
    explanation_job_id: str = ""
    active_job_ids: list[str] = field(default_factory=list)

    persistence_warning: str = ""
    revision: int = 0
    created_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)

    def touch(self) -> None:
        self.updated_at = _now()

    def selected_component(self, component_id: int) -> ClaimComponent:
        if self.analysis is None:
            raise ValueError("The claim map is not ready yet.")
        return selected_components(self.analysis, [component_id])[0]

    def selected_components(self, component_ids: Iterable[int]) -> list[ClaimComponent]:
        if self.analysis is None:
            raise ValueError("The claim map is not ready yet.")
        return selected_components(self.analysis, list(component_ids))

    def proposal(self, component_id: int, index: int) -> WorkaroundProposal:
        values = self.proposals_by_component.get(component_id, [])
        if not values:
            raise ValueError("No saved candidate exists for this design lever.")
        if index < 0:
            index = len(values) + index
        if index < 0 or index >= len(values):
            raise ValueError("The requested candidate number is outside the saved history.")
        return values[index]

    def workstream(self, workstream_id: str) -> Workstream:
        value = self.workstreams.get(workstream_id)
        if value is None:
            raise ValueError("That design workstream no longer exists.")
        return value

    def candidate(self, candidate_id: str) -> CandidateRecord:
        value = self.candidates.get(candidate_id)
        if value is None:
            raise ValueError("That candidate no longer exists in this project history.")
        return value

    def assembly(self, assembly_id: str) -> ClaimAssembly:
        value = self.assemblies.get(assembly_id)
        if value is None:
            raise ValueError("That claim assembly no longer exists.")
        return value

    def to_public(self) -> dict[str, Any]:
        patent_payload = self.patent.to_dict() if self.patent is not None else None
        analysis_payload = self.analysis.model_dump(mode="json") if self.analysis is not None else None
        spans_payload: dict[str, list[dict[str, int]]] = {"granular": [], "broad": []}
        if self.analysis is not None and self.claim_text:
            granular_spans, _ = find_component_spans(self.claim_text, self.analysis.components)
            broad_spans, _ = find_component_spans(self.claim_text, self.analysis.broad_components)
            spans_payload = {
                "granular": [
                    {"component_id": item.component_id, "start": item.start, "end": item.end}
                    for item in granular_spans
                ],
                "broad": [
                    {"component_id": item.component_id, "start": item.start, "end": item.end}
                    for item in broad_spans
                ],
            }
        proposals = {
            str(component_id): [item.model_dump(mode="json") for item in values]
            for component_id, values in self.proposals_by_component.items()
        }
        accepted_candidates = [item.id for item in self.candidates.values() if item.status == "accepted"]
        return {
            "id": self.id,
            "source_url": self.source_url,
            "patent": patent_payload,
            "claim_text": self.claim_text,
            "claim_number": self.claim_number,
            "analysis": analysis_payload,
            "component_spans": spans_payload,
            "proposals_by_component": proposals,
            "explanations": {key: value.model_dump(mode="json") for key, value in self.explanations.items()},
            "candidate_explanations": {key: value.model_dump(mode="json") for key, value in self.candidate_explanations.items()},
            "workstreams": {key: value.model_dump(mode="json") for key, value in self.workstreams.items()},
            "candidates": {key: value.model_dump(mode="json") for key, value in self.candidates.items()},
            "assemblies": {key: value.model_dump(mode="json") for key, value in self.assemblies.items()},
            "strategic_reports": {
                key: value.model_dump(mode="json") for key, value in self.strategic_reports.items()
            },
            "prior_art_reports": {
                key: value.model_dump(mode="json") for key, value in self.prior_art_reports.items()
            },
            "filing_packages": {
                key: value.model_dump(mode="json") for key, value in self.filing_packages.items()
            },
            "activity": [item.model_dump(mode="json") for item in self.activity],
            "counts": {
                "workstreams": len(self.workstreams),
                "candidates": len(self.candidates),
                "accepted_candidates": len(accepted_candidates),
                "assemblies": len(self.assemblies),
                "strategic_reports": len(self.strategic_reports),
                "prior_art_reports": len(self.prior_art_reports),
                "filing_versions": len(self.filing_packages),
            },
            "analysis_job_id": self.analysis_job_id,
            "workaround_job_id": self.workaround_job_id,
            "explanation_job_id": self.explanation_job_id,
            "active_job_ids": list(self.active_job_ids),
            "persistence_warning": self.persistence_warning,
            "revision": self.revision,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    def to_persisted(self) -> dict[str, Any]:
        return {
            "source_url": self.source_url,
            "patent": self.patent.to_dict() if self.patent else None,
            "claim_text": self.claim_text,
            "claim_number": self.claim_number,
            "analysis": self.analysis.model_dump(mode="json") if self.analysis else None,
            "proposals_by_component": {
                str(key): [item.model_dump(mode="json") for item in values]
                for key, values in self.proposals_by_component.items()
            },
            "explanations": {key: value.model_dump(mode="json") for key, value in self.explanations.items()},
            "candidate_explanations": {key: value.model_dump(mode="json") for key, value in self.candidate_explanations.items()},
            # Provider jobs are process-local. Never persist workstream job
            # identifiers because a restarted application cannot resume those
            # in-memory tasks. Keeping them would make a reopened project look
            # busy forever and could interfere with idempotent generation.
            "workstreams": {
                key: {**value.model_dump(mode="json"), "active_job_ids": []}
                for key, value in self.workstreams.items()
            },
            "candidates": {key: value.model_dump(mode="json") for key, value in self.candidates.items()},
            "assemblies": {key: value.model_dump(mode="json") for key, value in self.assemblies.items()},
            "strategic_reports": {
                key: value.model_dump(mode="json") for key, value in self.strategic_reports.items()
            },
            "prior_art_reports": {
                key: value.model_dump(mode="json") for key, value in self.prior_art_reports.items()
            },
            "filing_packages": {
                key: value.model_dump(mode="json") for key, value in self.filing_packages.items()
            },
            "activity": [item.model_dump(mode="json") for item in self.activity[-MAX_ACTIVITY_EVENTS:]],
            "revision": self.revision,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


class CaseStore:
    def __init__(self, settings: AppSettings, max_cases: int = 80):
        self.settings = settings
        self.max_cases = max_cases
        self._cases: dict[str, CaseState] = {}
        self._lock = threading.RLock()

    # ------------------------------------------------------------------
    # Case creation and loading
    # ------------------------------------------------------------------
    def create_from_patent(self, patent: PatentDocument) -> CaseState:
        state = CaseState(id=self._new_id(), source_url=patent.source_url, patent=patent)
        return self._put(state)

    def create_manual(self, claim_text: str, source_url: str = "") -> CaseState:
        claim_text = validate_claim_text(claim_text)
        number_hint = claim_number_hint(claim_text)
        number = int(number_hint) if number_hint and number_hint.isdigit() else None
        state = CaseState(
            id=self._new_id(),
            source_url=source_url.strip()[:4096],
            claim_text=claim_text,
            claim_number=number,
            revision=1,
        )
        self._event(state, "case_created", "Claim project created", "Manual claim text was opened.")
        return self._put(state)

    def create_from_session(self, path: Path) -> CaseState:
        raw = load_project_session(path)
        analysis = _validate_optional(ClaimAnalysis, raw.get("analysis"))
        if analysis is not None:
            analysis.normalize_all_ids()
        proposals = _load_legacy_proposals(raw.get("proposals_by_component"))
        state = CaseState(
            id=self._new_id(),
            source_url=str(raw.get("source_url", "")),
            patent=_patent_from_mapping(raw.get("patent")),
            claim_text=str(raw["claim_text"]),
            claim_number=_safe_int(raw.get("claim_number")) or _claim_number_as_int(str(raw["claim_text"])),
            analysis=analysis,
            proposals_by_component=proposals,
            explanations=_keyed_model_mapping(raw.get("explanations"), DeepExplanation, 5_000),
            candidate_explanations=_keyed_model_mapping(raw.get("candidate_explanations"), DeepExplanation, 5_000),
            workstreams=_model_mapping(raw.get("workstreams"), Workstream, MAX_WORKSTREAMS),
            candidates=_model_mapping(raw.get("candidates"), CandidateRecord, MAX_CANDIDATES),
            assemblies=_model_mapping(raw.get("assemblies"), ClaimAssembly, MAX_ASSEMBLIES),
            strategic_reports=_model_mapping(raw.get("strategic_reports"), StrategicReportRecord, MAX_REPORTS),
            prior_art_reports=_model_mapping(raw.get("prior_art_reports"), PriorArtReportRecord, MAX_REPORTS),
            filing_packages=_model_mapping(raw.get("filing_packages"), FilingPackageRecord, MAX_FILING_VERSIONS),
            activity=_model_list(raw.get("activity"), ActivityEvent, MAX_ACTIVITY_EVENTS),
            revision=max(1, _safe_int(raw.get("revision")) or 1),
            created_at=_safe_timestamp(raw.get("created_at")) or _now(),
            updated_at=_safe_timestamp(raw.get("updated_at")) or _now(),
        )
        # Background provider jobs live only in the current Python process.
        # Defensive clearing also protects projects written by earlier releases
        # that accidentally serialized transient workstream job identifiers.
        for stream in state.workstreams.values():
            stream.active_job_ids = []

        # A v1/v2/v3 legacy file may have single-lever proposals but no project
        # workstreams. Preserve them and expose them through a migrated history.
        if not state.workstreams and state.analysis is not None and state.proposals_by_component:
            self._migrate_legacy_proposals(state)
        self._event(state, "project_loaded", "Saved project reopened", path.name)
        return self._put(state)

    def create_demo(self) -> CaseState:
        claim = (
            "1. A sensing system comprising: an optical emitter configured to transmit a coded pulse toward a target; "
            "a detector array configured to receive reflected optical energy; a timing circuit configured to determine a "
            "round-trip interval; and a processor configured to calculate a target distance from the round-trip interval "
            "and output a distance estimate to a control interface."
        )
        analysis = ClaimAnalysis.model_validate(
            {
                "claim_type": "independent",
                "plain_language_summary": "The system emits coded light, detects the reflection, measures travel time, and converts that timing into a distance output.",
                "intended_result": "Produce a usable estimate of distance to a target.",
                "governing_principles": ["Propagation time", "Signal detection", "Timing measurement", "Distance estimation"],
                "components": [
                    _demo_component(1, "an optical emitter", "optical emitter", "structure"),
                    _demo_component(2, "configured to transmit", "transmit operation", "action"),
                    _demo_component(3, "a coded pulse", "coded pulse", "signal_or_data"),
                    _demo_component(4, "toward a target", "target direction", "relationship"),
                    _demo_component(5, "a detector array", "detector array", "structure"),
                    _demo_component(6, "reflected optical energy", "reflected light", "signal_or_data"),
                    _demo_component(7, "a timing circuit", "timing circuit", "structure"),
                    _demo_component(8, "a round-trip interval", "round-trip interval", "constraint"),
                    _demo_component(9, "a processor", "processor", "structure"),
                    _demo_component(10, "calculate a target distance", "distance calculation", "action"),
                    _demo_component(11, "output a distance estimate", "distance output", "result"),
                    _demo_component(12, "to a control interface", "control-interface coupling", "relationship"),
                ],
                "broad_components": [
                    _demo_component(13, "an optical emitter configured to transmit a coded pulse toward a target", "active optical illumination chain", "structure", "broad"),
                    _demo_component(14, "a detector array configured to receive reflected optical energy", "reflected-energy sensing chain", "structure", "broad"),
                    _demo_component(15, "determine a round-trip interval", "time-of-flight measurement architecture", "action", "broad"),
                    _demo_component(16, "calculate a target distance from the round-trip interval", "time-to-distance conversion", "action", "broad"),
                ],
                "quality_score": 96,
                "quality_notes": ["Offline demo data; no OpenAI request was made."],
                "analysis_cautions": ["This synthetic claim exists only to demonstrate the interface."],
            }
        ).normalize_all_ids()
        legacy = _demo_legacy_proposal()
        patent = PatentDocument(
            source_url="",
            title="Synthetic distance-sensing system — offline interface demonstration",
            publication_number="DEMO-0001",
            abstract="A synthetic patent record included solely to exercise complete-claim selection, mixed design levers, workstreams, history, assembly, prior-art evidence, and filing-readiness views without a network or OpenAI request.",
            claims=(
                PatentClaim(1, claim),
                PatentClaim(2, "2. The sensing system of claim 1, wherein the coded pulse includes a pseudorandom binary sequence.", (1,)),
                PatentClaim(3, "3. The sensing system of claim 1, wherein the control interface modifies vehicle speed in response to the distance estimate.", (1,)),
            ),
            inventors=("Offline demonstration",),
            assignee="Patent Braker",
            parser_notes=("Synthetic offline record; not a real patent.",),
        )
        state = CaseState(
            id=self._new_id(),
            source_url="",
            patent=patent,
            claim_text=claim,
            claim_number=1,
            analysis=analysis,
            proposals_by_component={8: [legacy]},
            revision=1,
        )
        self._event(state, "case_created", "Offline demonstration opened", "No network or OpenAI request was made.")

        # Workstream 1: one atomic + one overlapping broad lever in one coordinated edit.
        ws1 = self._new_workstream(
            state,
            "Replace time-of-flight architecture",
            [8, 15],
            "Retain a usable distance estimate without measuring optical round-trip time.",
            "Prefer passive sensing and a prototype that can run on commodity processors.",
        )
        p1 = _demo_multi_proposal_timing()
        candidate1 = make_candidate_record(
            workstream_id=ws1.id,
            generation_number=1,
            components=state.selected_components(ws1.selected_component_ids),
            objective=ws1.objective,
            constraints=ws1.constraints,
            proposal=p1,
            candidate_claim=_apply_demo_edits(claim, p1.edits),
            warnings=[],
        )
        candidate1.status = "accepted"
        state.candidates[candidate1.id] = candidate1
        ws1.candidate_ids.append(candidate1.id)

        # Workstream 2: separate non-overlapping atomic/broad changes and five-history style seed.
        ws2 = self._new_workstream(
            state,
            "Change illumination and receiving chain",
            [1, 5, 13, 14],
            "Use a non-optical sensing path while preserving target-distance output.",
            "The candidate must tolerate darkness and airborne dust.",
        )
        p2 = _demo_multi_proposal_acoustic()
        candidate2 = make_candidate_record(
            workstream_id=ws2.id,
            generation_number=1,
            components=state.selected_components(ws2.selected_component_ids),
            objective=ws2.objective,
            constraints=ws2.constraints,
            proposal=p2,
            candidate_claim=_apply_demo_edits(claim, p2.edits),
            warnings=[],
        )
        candidate2.status = "accepted"
        state.candidates[candidate2.id] = candidate2
        ws2.candidate_ids.append(candidate2.id)

        assembly = build_claim_assembly(claim, [candidate1, candidate2], name="Acoustic carrier + correlation-derived range concept")
        assembly.accepted = True
        assembly.status = "accepted"
        state.assemblies[assembly.id] = assembly
        self._event(state, "assembly_created", "Two accepted workstreams assembled", assembly.name, assembly_id=assembly.id)

        prior = PriorArtReport(
            search_scope="Synthetic offline example showing how evidence is organized; no web search was performed.",
            queries_run=["stereo disparity distance measurement", "acoustic transducer target ranging"],
            references=[
                PriorArtReference(
                    title="Synthetic reference for interface demonstration",
                    source_type="other",
                    url="https://example.invalid/synthetic-reference",
                    identifier="DEMO-REFERENCE",
                    publication_date="",
                    priority_date="",
                    applicant_or_author="Patent Braker offline demo",
                    summary="A deliberately fictional placeholder used only to demonstrate the evidence-card layout.",
                    mapped_features=["geometric depth", "acoustic ranging"],
                    relevance="uncertain",
                    novelty_concern="No novelty conclusion is possible because this is not a real reference.",
                    verification_notes="Replace with verified primary-source evidence before relying on the report.",
                )
            ],
            feature_to_reference_analysis=["The demo shows where feature mapping and verification notes appear."],
            possible_reference_combinations=[],
            missing_evidence=["All real patent and non-patent literature evidence."],
            follow_up_searches=["Run a live standard or deep search with an API key."],
            search_limitations="Offline synthetic data is not prior art and must not be used as evidence.",
        )
        prior_record = PriorArtReportRecord(
            id=new_id("prior"),
            basis="assembly",
            assembly_id=assembly.id,
            custom_focus="Offline interface demonstration",
            depth="quick",
            report=prior,
            created_at=utc_now(),
        )
        state.prior_art_reports[prior_record.id] = prior_record

        filing_record = FilingPackageRecord(
            id=new_id("filing"),
            version=1,
            assembly_id=assembly.id,
            prior_art_report_ids=[prior_record.id],
            revision_request="",
            package=_demo_filing_package(assembly.assembled_claim),
            created_at=utc_now(),
        )
        state.filing_packages[filing_record.id] = filing_record
        self._event(state, "filing_package_created", "Offline filing-readiness example created", "Synthetic content only.", report_id=filing_record.id)
        state.touch()
        return self._put(state)

    # ------------------------------------------------------------------
    # Claim and analysis lifecycle
    # ------------------------------------------------------------------
    def select_claim(self, case_id: str, claim_number: int) -> CaseState:
        with self._lock:
            state = self.require(case_id)
            if state.patent is None:
                raise ValueError("This case does not contain a fetched patent document.")
            matching = next((item for item in state.patent.claims if item.number == claim_number), None)
            if matching is None:
                raise ValueError("That claim number was not reconstructed from the patent page.")
            state.claim_text = validate_claim_text(matching.text)
            state.claim_number = matching.number
            state.analysis = None
            state.proposals_by_component = {}
            state.explanations = {}
            state.workstreams = {}
            state.candidates = {}
            state.assemblies = {}
            state.strategic_reports = {}
            state.prior_art_reports = {}
            state.filing_packages = {}
            state.activity = []
            state.candidate_explanations = {}
            state.active_job_ids = []
            state.analysis_job_id = ""
            state.workaround_job_id = ""
            state.explanation_job_id = ""
            state.revision += 1
            state.touch()
            self._event(state, "claim_selected", f"Claim {matching.number} selected", "The complete reconstructed claim became the project source.")
            return state

    def get(self, case_id: str) -> CaseState | None:
        with self._lock:
            return self._cases.get(case_id)

    def require(self, case_id: str) -> CaseState:
        with self._lock:
            state = self._cases.get(case_id)
            if state is None:
                raise ValueError("This Patent Braker project is no longer available. Return home and reopen the patent or saved project.")
            return state

    def snapshot(self, case_id: str) -> CaseState:
        with self._lock:
            return copy.deepcopy(self.require(case_id))

    def public(self, case_id: str) -> dict[str, Any]:
        with self._lock:
            return self.require(case_id).to_public()

    def set_job_id(self, case_id: str, kind: str, job_id: str, *, scope_id: str = "") -> None:
        attribute = {
            "analysis": "analysis_job_id",
            "workaround": "workaround_job_id",
            "explanation": "explanation_job_id",
        }.get(kind)
        with self._lock:
            state = self.require(case_id)
            if attribute:
                setattr(state, attribute, job_id)
            if job_id and job_id not in state.active_job_ids:
                state.active_job_ids.append(job_id)
                state.active_job_ids = state.active_job_ids[-100:]
            if scope_id and scope_id in state.workstreams:
                stream = state.workstreams[scope_id]
                if job_id not in stream.active_job_ids:
                    stream.active_job_ids.append(job_id)
                    stream.active_job_ids = stream.active_job_ids[-20:]
                stream.updated_at = _now()
            state.touch()

    def finish_job(self, case_id: str, job_id: str, *, scope_id: str = "") -> None:
        with self._lock:
            state = self.require(case_id)
            state.active_job_ids = [item for item in state.active_job_ids if item != job_id]
            if scope_id and scope_id in state.workstreams:
                stream = state.workstreams[scope_id]
                stream.active_job_ids = [item for item in stream.active_job_ids if item != job_id]
                stream.updated_at = _now()
            state.touch()

    def update_analysis(
        self,
        case_id: str,
        analysis: ClaimAnalysis,
        *,
        expected_revision: int | None = None,
    ) -> None:
        with self._lock:
            state = self.require(case_id)
            self._require_revision(state, expected_revision)
            state.analysis = analysis.normalize_all_ids()
            state.touch()
            self._event(
                state,
                "claim_mapped",
                "Claim map completed",
                f"{len(analysis.components)} atomic and {len(analysis.broad_components)} broad design levers.",
            )
            self._autosave(state)

    # ------------------------------------------------------------------
    # Legacy single-lever methods
    # ------------------------------------------------------------------
    def add_proposal(
        self,
        case_id: str,
        component_id: int,
        proposal: WorkaroundProposal,
        *,
        expected_revision: int | None = None,
    ) -> int:
        with self._lock:
            state = self.require(case_id)
            self._require_revision(state, expected_revision)
            state.selected_component(component_id)
            values = state.proposals_by_component.setdefault(component_id, [])
            values.append(proposal)
            del values[:-MAX_PROPOSALS_PER_COMPONENT]
            state.touch()
            self._autosave(state)
            return len(values) - 1

    def save_explanation(
        self,
        case_id: str,
        key: str,
        value: DeepExplanation,
        *,
        expected_revision: int | None = None,
    ) -> None:
        with self._lock:
            state = self.require(case_id)
            self._require_revision(state, expected_revision)
            state.explanations[key] = value
            state.touch()

    # ------------------------------------------------------------------
    # Workstreams and immutable candidate history
    # ------------------------------------------------------------------
    def create_workstream(
        self,
        case_id: str,
        *,
        name: str,
        component_ids: list[int],
        objective: str = "",
        constraints: str = "",
    ) -> Workstream:
        with self._lock:
            state = self.require(case_id)
            stream = self._new_workstream(state, name, component_ids, objective, constraints)
            self._event(
                state,
                "workstream_created",
                f"Workstream created: {stream.name}",
                f"{len(stream.selected_component_ids)} mixed atomic/broad design levers selected.",
                workstream_id=stream.id,
            )
            state.touch()
            self._autosave(state)
            return copy.deepcopy(stream)

    def _new_workstream(
        self,
        state: CaseState,
        name: str,
        component_ids: list[int],
        objective: str,
        constraints: str,
    ) -> Workstream:
        if len(state.workstreams) >= MAX_WORKSTREAMS:
            raise ValueError(f"A project may contain at most {MAX_WORKSTREAMS} workstreams.")
        components = state.selected_components(component_ids)
        cleaned_name = " ".join(name.split()).strip()[:180]
        if not cleaned_name:
            cleaned_name = " + ".join(item.short_name for item in components[:3])
            if len(components) > 3:
                cleaned_name += f" + {len(components) - 3} more"
        now = _now()
        stream = Workstream(
            id=new_id("ws"),
            name=cleaned_name,
            selected_component_ids=[item.id for item in components],
            objective=objective.strip()[:8000],
            constraints=constraints.strip()[:8000],
            status="active",
            candidate_ids=[],
            active_job_ids=[],
            created_at=now,
            updated_at=now,
        )
        state.workstreams[stream.id] = stream
        return stream

    def update_workstream(
        self,
        case_id: str,
        workstream_id: str,
        *,
        name: str | None = None,
        component_ids: list[int] | None = None,
        objective: str | None = None,
        constraints: str | None = None,
        status: str | None = None,
    ) -> Workstream:
        with self._lock:
            state = self.require(case_id)
            stream = state.workstream(workstream_id)
            before = list(stream.selected_component_ids)
            if name is not None:
                cleaned = " ".join(str(name).split()).strip()[:180]
                if not cleaned:
                    raise ValueError("Workstream name cannot be empty.")
                stream.name = cleaned
            if component_ids is not None:
                stream.selected_component_ids = [item.id for item in state.selected_components(component_ids)]
            if objective is not None:
                stream.objective = str(objective).strip()[:8000]
            if constraints is not None:
                stream.constraints = str(constraints).strip()[:8000]
            if status is not None:
                if status not in {"active", "paused", "complete", "archived"}:
                    raise ValueError("Unsupported workstream status.")
                stream.status = status
            stream.updated_at = _now()
            state.touch()
            detail = "Workstream settings updated."
            if before != stream.selected_component_ids:
                detail = (
                    "The selected lever set changed. Existing candidates keep their original immutable lever snapshots; "
                    "future generations use the new selection."
                )
            self._event(state, "workstream_updated", f"Workstream updated: {stream.name}", detail, workstream_id=stream.id)
            self._autosave(state)
            return copy.deepcopy(stream)

    def add_candidate(
        self,
        case_id: str,
        workstream_id: str,
        proposal: MultiWorkaroundProposal,
        candidate_claim: str,
        warnings: list[str],
        *,
        expected_revision: int | None = None,
        component_ids_snapshot: list[int] | None = None,
        objective_snapshot: str | None = None,
        constraints_snapshot: str | None = None,
    ) -> CandidateRecord:
        with self._lock:
            state = self.require(case_id)
            self._require_revision(state, expected_revision)
            if len(state.candidates) >= MAX_CANDIDATES:
                raise ValueError(f"A project may contain at most {MAX_CANDIDATES} candidates.")
            stream = state.workstream(workstream_id)
            # A workstream may be edited while an asynchronous generation is
            # running. Preserve the exact lever/objective/constraint snapshot
            # that was submitted, rather than silently relabeling the result
            # with the workstream's newer settings.
            snapshot_ids = list(stream.selected_component_ids) if component_ids_snapshot is None else list(component_ids_snapshot)
            components = state.selected_components(snapshot_ids)
            objective_value = stream.objective if objective_snapshot is None else str(objective_snapshot)
            constraints_value = stream.constraints if constraints_snapshot is None else str(constraints_snapshot)
            generation = len(stream.candidate_ids) + 1
            record = make_candidate_record(
                workstream_id=stream.id,
                generation_number=generation,
                components=components,
                objective=objective_value,
                constraints=constraints_value,
                proposal=proposal,
                candidate_claim=candidate_claim,
                warnings=warnings,
            )
            state.candidates[record.id] = record
            stream.candidate_ids.append(record.id)
            stream.updated_at = _now()
            state.touch()
            self._event(
                state,
                "candidate_created",
                f"Candidate {generation} generated: {record.proposal.title}",
                f"Preserved a snapshot of {len(record.selected_component_ids)} selected design levers.",
                workstream_id=stream.id,
                candidate_id=record.id,
            )
            self._autosave(state)
            return copy.deepcopy(record)

    def update_candidate_review(
        self,
        case_id: str,
        candidate_id: str,
        *,
        status: str | None = None,
        notes: str | None = None,
    ) -> CandidateRecord:
        with self._lock:
            state = self.require(case_id)
            candidate = state.candidate(candidate_id)
            if status is not None:
                if status not in {"review", "accepted", "rejected"}:
                    raise ValueError("Candidate status must be review, accepted, or rejected.")
                candidate.status = status
            if notes is not None:
                candidate.review_notes = str(notes).strip()[:20000]
            candidate.updated_at = _now()
            state.touch()
            self._event(
                state,
                "candidate_reviewed",
                f"Candidate marked {candidate.status}",
                candidate.review_notes or candidate.proposal.title,
                workstream_id=candidate.workstream_id,
                candidate_id=candidate.id,
            )
            self._autosave(state)
            return copy.deepcopy(candidate)

    def save_candidate_explanation(
        self,
        case_id: str,
        key: str,
        value: DeepExplanation,
        *,
        expected_revision: int | None = None,
    ) -> None:
        with self._lock:
            state = self.require(case_id)
            self._require_revision(state, expected_revision)
            state.candidate_explanations[key] = value
            state.touch()

    # ------------------------------------------------------------------
    # Assembly
    # ------------------------------------------------------------------
    def create_assembly(self, case_id: str, *, name: str, candidate_ids: list[str]) -> ClaimAssembly:
        with self._lock:
            state = self.require(case_id)
            if len(state.assemblies) >= MAX_ASSEMBLIES:
                raise ValueError(f"A project may contain at most {MAX_ASSEMBLIES} assemblies.")
            candidates = [state.candidate(item) for item in candidate_ids]
            not_accepted = [item.id for item in candidates if item.status != "accepted"]
            if not_accepted:
                raise ValueError("Only accepted candidates can be assembled. Review and accept each selected candidate first.")
            assembly = build_claim_assembly(state.claim_text, candidates, name=name)
            state.assemblies[assembly.id] = assembly
            state.touch()
            self._event(
                state,
                "assembly_created",
                f"Claim assembly created: {assembly.name}",
                f"Combined {len(candidates)} accepted candidates; {len(assembly.conflicts)} overlap conflicts detected.",
                assembly_id=assembly.id,
            )
            self._autosave(state)
            return copy.deepcopy(assembly)

    def resolve_assembly(
        self,
        case_id: str,
        assembly_id: str,
        conflict_id: str,
        *,
        resolution: str,
        candidate_id: str = "",
        custom_text: str = "",
    ) -> ClaimAssembly:
        with self._lock:
            state = self.require(case_id)
            assembly = state.assembly(assembly_id)
            candidates = [state.candidate(item) for item in assembly.candidate_ids]
            rebuilt = resolve_assembly_conflict(
                state.claim_text,
                candidates,
                assembly,
                conflict_id,
                resolution=resolution,
                candidate_id=candidate_id,
                custom_text=custom_text,
            )
            state.assemblies[assembly_id] = rebuilt
            state.touch()
            self._event(
                state,
                "assembly_conflict_resolved",
                f"Assembly conflict resolved: {rebuilt.name}",
                f"{sum(1 for item in rebuilt.conflicts if item.resolution == 'unresolved')} conflicts remain.",
                assembly_id=assembly_id,
            )
            self._autosave(state)
            return copy.deepcopy(rebuilt)

    def accept_assembly(self, case_id: str, assembly_id: str) -> ClaimAssembly:
        with self._lock:
            state = self.require(case_id)
            assembly = state.assembly(assembly_id)
            if any(item.resolution == "unresolved" for item in assembly.conflicts):
                raise ValueError("Resolve every overlapping candidate conflict before accepting this assembly.")
            assembly.accepted = True
            assembly.status = "accepted"
            assembly.updated_at = _now()
            state.touch()
            self._event(
                state,
                "assembly_accepted",
                f"Assembly accepted: {assembly.name}",
                "This accepted engineering claim is now available to prior-art and filing-readiness workflows.",
                assembly_id=assembly.id,
            )
            self._autosave(state)
            return copy.deepcopy(assembly)

    # ------------------------------------------------------------------
    # Strategic intelligence, prior art, and filing readiness
    # ------------------------------------------------------------------
    def add_strategic_report(
        self,
        case_id: str,
        *,
        patent_urls: list[str],
        end_goal: str,
        infringement_concern: str,
        must_preserve: str,
        constraints: str,
        jurisdictions: str,
        timing: str,
        report: StrategicIntelligenceReport,
    ) -> StrategicReportRecord:
        with self._lock:
            state = self.require(case_id)
            if len(state.strategic_reports) >= MAX_REPORTS:
                raise ValueError(f"A project may contain at most {MAX_REPORTS} strategic reports.")
            record = StrategicReportRecord(
                id=new_id("strategy"),
                patent_urls=patent_urls[:8],
                end_goal=end_goal.strip()[:20000],
                infringement_concern=infringement_concern.strip()[:20000],
                must_preserve=must_preserve.strip()[:12000],
                constraints=constraints.strip()[:12000],
                jurisdictions=jurisdictions.strip()[:2000],
                timing=timing.strip()[:2000],
                report=report,
                created_at=_now(),
            )
            state.strategic_reports[record.id] = record
            state.touch()
            self._event(
                state,
                "strategic_report_created",
                "Strategic Patent Intelligence report completed",
                f"Reviewed {len(record.patent_urls)} patent source(s) and proposed {len(report.recommended_workstreams)} workstreams.",
                report_id=record.id,
            )
            self._autosave(state)
            return copy.deepcopy(record)

    def create_workstream_from_strategy(
        self,
        case_id: str,
        report_id: str,
        recommendation_index: int,
        component_ids: list[int],
    ) -> Workstream:
        with self._lock:
            state = self.require(case_id)
            record = state.strategic_reports.get(report_id)
            if record is None:
                raise ValueError("That strategic report no longer exists.")
            if recommendation_index < 0 or recommendation_index >= len(record.report.recommended_workstreams):
                raise ValueError("That recommended workstream is outside the report.")
            recommendation = record.report.recommended_workstreams[recommendation_index]
            return self.create_workstream(
                case_id,
                name=recommendation.name,
                component_ids=component_ids,
                objective=recommendation.objective,
                constraints=recommendation.technical_direction,
            )

    def add_prior_art_report(
        self,
        case_id: str,
        *,
        basis: str,
        assembly_id: str,
        custom_focus: str,
        depth: str,
        report: PriorArtReport,
        expected_revision: int | None = None,
    ) -> PriorArtReportRecord:
        with self._lock:
            state = self.require(case_id)
            self._require_revision(state, expected_revision)
            if len(state.prior_art_reports) >= MAX_REPORTS:
                raise ValueError(f"A project may contain at most {MAX_REPORTS} prior-art reports.")
            if basis not in {"original_claim", "assembly", "custom"}:
                raise ValueError("Prior-art basis must be original_claim, assembly, or custom.")
            if basis == "assembly":
                state.assembly(assembly_id)
            record = PriorArtReportRecord(
                id=new_id("prior"),
                basis=basis,
                assembly_id=assembly_id if basis == "assembly" else "",
                custom_focus=custom_focus.strip()[:12000],
                depth=depth,
                report=report,
                created_at=_now(),
            )
            state.prior_art_reports[record.id] = record
            state.touch()
            self._event(
                state,
                "prior_art_report_created",
                f"{depth.title()} prior-art discovery completed",
                f"Stored {len(report.references)} evidence leads with verification notes.",
                report_id=record.id,
            )
            self._autosave(state)
            return copy.deepcopy(record)

    def add_manual_prior_art_reference(
        self,
        case_id: str,
        report_id: str,
        reference: PriorArtReference,
    ) -> PriorArtReportRecord:
        with self._lock:
            state = self.require(case_id)
            record = state.prior_art_reports.get(report_id)
            if record is None:
                raise ValueError("That prior-art report no longer exists.")
            urls = {item.url for item in record.report.references}
            if reference.url in urls:
                raise ValueError("That source URL already exists in this prior-art report.")
            if len(record.report.references) >= 100:
                raise ValueError("This prior-art report has reached its 100-reference limit.")
            record.report.references.append(reference)
            state.touch()
            self._event(
                state,
                "prior_art_reference_added",
                f"Manual evidence added: {reference.title}",
                reference.url,
                report_id=record.id,
            )
            self._autosave(state)
            return copy.deepcopy(record)

    def add_filing_package(
        self,
        case_id: str,
        *,
        assembly_id: str,
        prior_art_report_ids: list[str],
        package: FilingPackage,
        parent_id: str = "",
        revision_request: str = "",
        expected_revision: int | None = None,
    ) -> FilingPackageRecord:
        with self._lock:
            state = self.require(case_id)
            self._require_revision(state, expected_revision)
            if len(state.filing_packages) >= MAX_FILING_VERSIONS:
                raise ValueError(f"A project may contain at most {MAX_FILING_VERSIONS} filing-package versions.")
            assembly = state.assembly(assembly_id)
            if not assembly.accepted:
                raise ValueError("Accept the assembled claim before building a filing-readiness package.")
            for report_id in prior_art_report_ids:
                if report_id not in state.prior_art_reports:
                    raise ValueError("One selected prior-art report no longer exists.")
            if parent_id and parent_id not in state.filing_packages:
                raise ValueError("The parent filing-package version no longer exists.")
            version = 1 + max((item.version for item in state.filing_packages.values()), default=0)
            record = FilingPackageRecord(
                id=new_id("filing"),
                version=version,
                parent_id=parent_id,
                assembly_id=assembly_id,
                prior_art_report_ids=list(dict.fromkeys(prior_art_report_ids))[:100],
                revision_request=revision_request.strip()[:20000],
                package=package,
                created_at=_now(),
            )
            state.filing_packages[record.id] = record
            state.touch()
            self._event(
                state,
                "filing_package_created" if not parent_id else "filing_package_revised",
                f"Filing-readiness package v{record.version} saved",
                revision_request.strip() or "Initial package build.",
                report_id=record.id,
                assembly_id=assembly_id,
            )
            self._autosave(state)
            return copy.deepcopy(record)

    # ------------------------------------------------------------------
    # Recent projects and persistence
    # ------------------------------------------------------------------
    @staticmethod
    def _require_revision(state: CaseState, expected_revision: int | None) -> None:
        if expected_revision is not None and state.revision != expected_revision:
            raise ValueError(
                "The selected claim changed while this operation was running. "
                "Patent Braker discarded the late result; start the action again on the current claim."
            )

    def recent_sessions(self, limit: int = 8) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        directory = sessions_directory()
        candidates: list[tuple[float, Path]] = []
        try:
            if directory.is_symlink():
                return []
            for path in directory.iterdir():
                if path.name.startswith(".") or path.suffix.casefold() != ".json":
                    continue
                try:
                    metadata = path.lstat()
                except OSError:
                    continue
                if not stat.S_ISREG(metadata.st_mode):
                    continue
                candidates.append((metadata.st_mtime, path))
        except OSError:
            return []

        for modified, path in sorted(candidates, key=lambda item: item[0], reverse=True)[: max(0, min(int(limit), 100))]:
            try:
                raw = load_project_session(path)
            except (OSError, ValueError):
                continue
            workstreams = raw.get("workstreams", {})
            saved_candidates = raw.get("candidates", {})
            items.append(
                {
                    "filename": path.name,
                    "claim_number": claim_number_hint(str(raw.get("claim_text", ""))) or "Claim",
                    "preview": str(raw.get("claim_text", ""))[:180]
                    + ("…" if len(str(raw.get("claim_text", ""))) > 180 else ""),
                    "source_url": str(raw.get("source_url", "")),
                    "has_analysis": isinstance(raw.get("analysis"), dict),
                    "proposal_count": len(saved_candidates) if isinstance(saved_candidates, dict) else 0,
                    "workstream_count": len(workstreams) if isinstance(workstreams, dict) else 0,
                    "modified_at": datetime.fromtimestamp(modified, tz=timezone.utc).isoformat(),
                }
            )
        return items

    def load_recent(self, filename: str) -> CaseState:
        safe_name = Path(filename).name
        if safe_name != filename or Path(safe_name).suffix.casefold() != ".json":
            raise ValueError("Invalid saved-project filename.")
        target = sessions_directory() / safe_name
        try:
            metadata = target.lstat()
        except OSError as exc:
            raise ValueError("That saved project is no longer available.") from exc
        if not stat.S_ISREG(metadata.st_mode):
            raise ValueError("That saved project is not a regular file and cannot be opened.")
        return self.create_from_session(target)

    def clear_recent_sessions(self) -> dict[str, object]:
        """Delete only persisted recent-project JSON files.

        The running in-memory project remains available. This method deliberately
        does not remove settings, API keys, logs, diagnostics, exports, or other
        files in the owner-private data directory.
        """

        with self._lock:
            result = clear_recent_projects(directories=(sessions_directory(),), require_stopped=False)
        return result.to_public()

    def _autosave(self, state: CaseState) -> None:
        if not self.settings.autosave_sessions or not state.claim_text:
            state.persistence_warning = ""
            return
        try:
            save_project_session(state.to_persisted(), claim_text=state.claim_text)
            state.persistence_warning = ""
        except (OSError, ValueError) as exc:
            state.persistence_warning = (
                "Autosave could not write this project. Your current in-memory work is still available; "
                "export JSON or Markdown before closing Patent Braker."
            )
            LOGGER.warning("Project autosave failed without logging claim data (%s).", exc.__class__.__name__)

    def _put(self, state: CaseState) -> CaseState:
        with self._lock:
            if len(self._cases) >= self.max_cases:
                oldest = min(self._cases.values(), key=lambda item: item.updated_at)
                self._cases.pop(oldest.id, None)
            self._cases[state.id] = state
        return state

    def _event(
        self,
        state: CaseState,
        event_type: str,
        title: str,
        detail: str = "",
        *,
        workstream_id: str = "",
        candidate_id: str = "",
        assembly_id: str = "",
        report_id: str = "",
    ) -> None:
        state.activity.append(
            ActivityEvent(
                id=new_id("event"),
                event_type=event_type,
                title=title[:240],
                detail=detail[:12000],
                workstream_id=workstream_id,
                candidate_id=candidate_id,
                assembly_id=assembly_id,
                report_id=report_id,
                created_at=_now(),
            )
        )
        del state.activity[:-MAX_ACTIVITY_EVENTS]

    def _migrate_legacy_proposals(self, state: CaseState) -> None:
        if state.analysis is None:
            return
        for component_id, proposals in state.proposals_by_component.items():
            try:
                component = state.selected_component(component_id)
            except ValueError:
                continue
            stream = self._new_workstream(
                state,
                f"Imported history · {component.short_name}",
                [component_id],
                "Imported from an earlier Patent Braker single-lever session.",
                "Review all imported engineering and legal assumptions.",
            )
            for legacy in proposals:
                clean, warning = candidate_claim_text(state.claim_text, component, legacy)
                multi = MultiWorkaroundProposal(
                    title=legacy.title,
                    targeted_component_ids=[component_id],
                    edits=[
                        WorkaroundEdit(
                            component_ids=[component_id],
                            removed_text=component.exact_text,
                            replacement_text=legacy.replacement_text,
                            rationale=legacy.claim_distinction_analysis,
                            implementation_note=legacy.technical_mechanism,
                        )
                    ],
                    technical_mechanism=legacy.technical_mechanism,
                    result_equivalence=legacy.result_equivalence,
                    coverage_explanation=[f"Lever {component_id}: {legacy.claim_distinction_analysis}"],
                    implementation_steps=legacy.implementation_steps or ["Review imported implementation detail."],
                    benefits=legacy.benefits,
                    drawbacks=legacy.drawbacks,
                    tradeoffs=legacy.tradeoffs,
                    failure_modes=legacy.failure_modes,
                    verification_tests=legacy.verification_tests or ["Revalidate the imported candidate."],
                    assumptions=["Imported from a legacy one-lever session."],
                    feasibility=legacy.feasibility,
                    realism_score=legacy.realism_score,
                    claim_distinction_analysis=legacy.claim_distinction_analysis,
                    doctrine_of_equivalents_risk=legacy.doctrine_of_equivalents_risk,
                    related_claims_risk=legacy.related_claims_risk,
                    bottom_line=legacy.bottom_line,
                )
                record = make_candidate_record(
                    workstream_id=stream.id,
                    generation_number=len(stream.candidate_ids) + 1,
                    components=[component],
                    objective=stream.objective,
                    constraints=stream.constraints,
                    proposal=multi,
                    candidate_claim=clean,
                    warnings=[warning] if warning else [],
                )
                state.candidates[record.id] = record
                stream.candidate_ids.append(record.id)

    @staticmethod
    def _new_id() -> str:
        return secrets.token_urlsafe(15)


# ---------------------------------------------------------------------------
# Strict parsing helpers
# ---------------------------------------------------------------------------

def _claim_number_as_int(claim_text: str) -> int | None:
    value = claim_number_hint(claim_text)
    return int(value) if value and value.isdigit() else None


def _safe_int(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if number >= 0 else None


def _safe_timestamp(value: object) -> str:
    return str(value)[:80] if isinstance(value, str) and value.strip() else ""


def _validate_optional(model, value):
    if not isinstance(value, dict):
        return None
    try:
        return model.model_validate(value)
    except Exception as exc:
        raise ValueError(f"The saved project contains invalid {model.__name__} data.") from exc


def _model_mapping(value: object, model, limit: int):
    result = {}
    if not isinstance(value, dict):
        return result
    for key, item in list(value.items())[:limit]:
        if not isinstance(key, str) or not isinstance(item, dict):
            continue
        try:
            parsed = model.model_validate(item)
        except Exception:
            continue
        result[parsed.id] = parsed
    return result


def _keyed_model_mapping(value: object, model, limit: int):
    """Load a model mapping whose values do not carry their storage key.

    Explanation records are intentionally keyed by a stable composite identifier
    (for example ``candidate_id:segment``) rather than by a model-level ``id``
    field.  Preserve and sanitize that persisted key instead of requiring the
    value model to manufacture one.
    """
    result = {}
    if not isinstance(value, dict):
        return result
    for key, item in list(value.items())[:limit]:
        if not isinstance(key, str) or not key.strip() or not isinstance(item, dict):
            continue
        try:
            parsed = model.model_validate(item)
        except Exception:
            continue
        result[key.strip()[:512]] = parsed
    return result


def _model_list(value: object, model, limit: int):
    result = []
    if not isinstance(value, list):
        return result
    for item in value[-limit:]:
        if not isinstance(item, dict):
            continue
        try:
            result.append(model.model_validate(item))
        except Exception:
            continue
    return result


def _load_legacy_proposals(value: object) -> dict[int, list[WorkaroundProposal]]:
    result: dict[int, list[WorkaroundProposal]] = {}
    if not isinstance(value, dict):
        return result
    for key, items in list(value.items())[:500]:
        try:
            component_id = int(key)
        except (TypeError, ValueError):
            continue
        if component_id <= 0 or not isinstance(items, list):
            continue
        bucket: list[WorkaroundProposal] = []
        for raw in items[-MAX_PROPOSALS_PER_COMPONENT:]:
            if not isinstance(raw, dict):
                continue
            try:
                bucket.append(WorkaroundProposal.model_validate(raw))
            except Exception:
                continue
        result[component_id] = bucket
    return result


def _patent_from_mapping(value: object) -> PatentDocument | None:
    if not isinstance(value, dict):
        return None
    claims_raw = value.get("claims", [])
    if not isinstance(claims_raw, list):
        return None
    claims: list[PatentClaim] = []
    for raw in claims_raw[:500]:
        if not isinstance(raw, dict):
            continue
        try:
            number = int(raw.get("number", 0))
            text = validate_claim_text(str(raw.get("text", "")))
            dependent = tuple(int(item) for item in raw.get("dependent_on", []) if int(item) > 0)
        except Exception:
            continue
        if number > 0:
            claims.append(PatentClaim(number, text, dependent))
    if not claims:
        return None
    return PatentDocument(
        source_url=str(value.get("source_url", ""))[:4096],
        title=str(value.get("title", ""))[:2000],
        publication_number=str(value.get("publication_number", ""))[:300],
        abstract=str(value.get("abstract", ""))[:30000],
        claims=tuple(claims),
        inventors=tuple(str(item)[:500] for item in value.get("inventors", [])[:100]) if isinstance(value.get("inventors"), list) else (),
        assignee=str(value.get("assignee", ""))[:1000],
        filing_date=str(value.get("filing_date", ""))[:80],
        publication_date=str(value.get("publication_date", ""))[:80],
        fetched_at=str(value.get("fetched_at", ""))[:80] or _now(),
        parser_notes=tuple(str(item)[:2000] for item in value.get("parser_notes", [])[:50]) if isinstance(value.get("parser_notes"), list) else (),
    )


# ---------------------------------------------------------------------------
# Offline demo helpers
# ---------------------------------------------------------------------------

def _demo_component(component_id: int, exact_text: str, short_name: str, category: str, granularity: str = "granular") -> dict[str, Any]:
    return {
        "id": component_id,
        "exact_text": exact_text,
        "short_name": short_name,
        "category": category,
        "granularity": granularity,
        "first_principles_function": f"Provides the {short_name} function needed by the claimed sensing chain.",
        "why_it_limits_the_claim": f"The claim expressly requires {exact_text!r}, so changing this language can alter literal coverage.",
        "design_lever": f"Replace or reorganize the {short_name} while preserving the intended distance-estimation result.",
        "dependency_notes": "Coordinate changes with connected sensing, processing, and output stages.",
    }


def _demo_legacy_proposal() -> WorkaroundProposal:
    return WorkaroundProposal.model_validate(
        {
            "title": "Passive stereo depth estimation",
            "targeted_component_id": 8,
            "removed_text": "a round-trip interval",
            "replacement_text": "a disparity value derived from synchronized images captured at spatially separated viewpoints",
            "technical_mechanism": "Two calibrated cameras observe the same target. Corresponding image features are matched, disparity is measured, and triangulation produces depth without measuring emitted-pulse travel time.",
            "result_equivalence": "Both approaches generate a target-distance estimate for the downstream control interface, but the replacement obtains depth from geometry rather than optical round-trip timing.",
            "implementation_steps": ["Mount and calibrate two cameras.", "Synchronize image capture.", "Match features and estimate disparity.", "Triangulate depth and publish the distance estimate."],
            "benefits": ["No active emitter is required.", "Avoids direct round-trip timing hardware."],
            "drawbacks": ["Performance depends on visible texture and calibration.", "Low-light and occlusion cases require additional handling."],
            "tradeoffs": [
                {"dimension": "Latency", "direction": "mixed", "detail": "Image matching may add processing time but removes pulse timing acquisition."},
                {"dimension": "Energy", "direction": "better", "detail": "Passive cameras can avoid emitter power."},
            ],
            "failure_modes": ["Feature-poor surfaces", "Camera miscalibration", "Occlusion"],
            "verification_tests": ["Compare depth error across range.", "Test low-texture targets.", "Measure latency and calibration drift."],
            "feasibility": "medium",
            "realism_score": 79,
            "claim_distinction_analysis": "The selected timing variable is replaced with geometric disparity rather than a measured pulse round trip.",
            "doctrine_of_equivalents_risk": "Legal equivalence remains uncertain because both mechanisms estimate distance, despite materially different sensing physics.",
            "related_claims_risk": "Other claims may independently cover camera-based depth or broader distance-estimation functions.",
            "bottom_line": "Technically plausible where lighting and visual texture are adequate; validation should focus on accuracy, calibration, and adverse scenes.",
        }
    )


def _demo_multi_proposal_timing() -> MultiWorkaroundProposal:
    return MultiWorkaroundProposal.model_validate(
        {
            "title": "Correlation-derived range proxy instead of explicit round-trip timing",
            "targeted_component_ids": [8, 15],
            "edits": [
                {
                    "component_ids": [8, 15],
                    "uses_consequential_context": True,
                    "removed_text": "a timing circuit configured to determine a round-trip interval; and a processor configured to calculate a target distance from the round-trip interval",
                    "replacement_text": "a correlation circuit configured to derive a range proxy from synchronized samples of received return energy; and a processor configured to calculate a target distance from the range proxy",
                    "rationale": "Correlation structure in the received return is converted into a range proxy without reciting an explicit round-trip interval.",
                    "implementation_note": "Sample the receive-chain output, correlate it against the transmitted code, and calibrate the correlation peak or feature vector to distance.",
                }
            ],
            "technical_mechanism": "A correlation front end compares synchronized samples of received return energy with the transmitted code and produces a calibrated range proxy. The downstream processor converts that proxy into the distance output.",
            "result_equivalence": "The control interface still receives a distance estimate, but the claim no longer requires an expressly determined round-trip interval as the intermediate representation.",
            "coverage_explanation": ["Atomic lever 8 changes the explicit round-trip interval into a calibrated correlation-derived range proxy.", "Broad lever 15 changes direct interval determination into receive-signal correlation and proxy extraction."],
            "implementation_steps": ["Digitize synchronized receive-chain samples.", "Correlate samples against the transmitted code.", "Calibrate proxy features against distance.", "Validate range error, latency, and multipath behavior."],
            "benefits": ["Avoids reciting an explicit round-trip interval as the intermediate value.", "Can reuse coded-return processing across optical or acoustic carriers."],
            "drawbacks": ["Correlation peaks can broaden or split under noise and multipath.", "Calibration must remain stable across environment and hardware variation."],
            "tradeoffs": [{"dimension": "Signal processing", "direction": "mixed", "detail": "Correlation can improve noise rejection but adds computation and calibration."}],
            "failure_modes": ["Multipath peak ambiguity", "Low signal-to-noise ratio", "Calibration drift"],
            "verification_tests": ["Range error across signal-to-noise ratios.", "Multipath and interference testing.", "Thermal calibration drift.", "End-to-end latency."],
            "assumptions": ["The receive chain exposes sufficiently sampled return-energy data and the transmitted code is known."],
            "feasibility": "medium",
            "realism_score": 82,
            "claim_distinction_analysis": "The selected language no longer expressly determines a round-trip interval; it derives a calibrated proxy from correlated receive-signal samples.",
            "doctrine_of_equivalents_risk": "Both systems estimate distance, so counsel must assess function-way-result and prosecution history.",
            "related_claims_risk": "Related claims may cover distance estimation more broadly.",
            "bottom_line": "A realistic signal-processing alternative when coded return samples are available and calibration can be validated.",
        }
    )


def _demo_multi_proposal_acoustic() -> MultiWorkaroundProposal:
    return MultiWorkaroundProposal.model_validate(
        {
            "title": "Ultrasonic transmit-and-receive front end",
            "targeted_component_ids": [1, 5, 13, 14],
            "edits": [
                {
                    "component_ids": [1, 13],
                    "removed_text": "an optical emitter configured to transmit a coded pulse toward a target",
                    "replacement_text": "an ultrasonic transducer configured to transmit a coded acoustic burst toward a target",
                    "rationale": "Acoustic pressure waves replace emitted optical energy.",
                    "implementation_note": "Use a piezoelectric or MEMS ultrasonic transmitter with coded excitation.",
                },
                {
                    "component_ids": [5, 14],
                    "removed_text": "a detector array configured to receive reflected optical energy",
                    "replacement_text": "an acoustic receiver configured to detect echoes of the coded acoustic burst",
                    "rationale": "Echo pressure is detected instead of reflected optical energy.",
                    "implementation_note": "Use matched filtering and time gating on the acoustic receiver output.",
                },
            ],
            "technical_mechanism": "An ultrasonic front end emits a coded acoustic burst and detects its echo. Downstream processing extracts a range-related signal while retaining a distance output.",
            "result_equivalence": "The system continues to sense a target and provide distance information, but the physical carrier and receive chain are acoustic.",
            "coverage_explanation": ["Atomic lever 1 becomes an ultrasonic transducer.", "Atomic lever 5 becomes an acoustic receiver.", "Broad lever 13 changes the illumination chain to acoustic emission.", "Broad lever 14 changes reflected-light sensing to echo detection."],
            "implementation_steps": ["Select acoustic frequency and transducers.", "Design coded excitation.", "Implement echo filtering.", "Test range and environmental robustness."],
            "benefits": ["Operates without visible light.", "Can tolerate some optical contamination."],
            "drawbacks": ["Slower propagation can increase update latency.", "Airflow and temperature influence accuracy."],
            "tradeoffs": [{"dimension": "Update rate", "direction": "worse", "detail": "Acoustic propagation limits rapid long-range updates."}],
            "failure_modes": ["Multipath echoes", "Acoustic cross-talk", "Temperature drift"],
            "verification_tests": ["Echo range error versus temperature.", "Multipath scene testing.", "Cross-talk testing."],
            "assumptions": ["Required range is compatible with air-coupled ultrasound."],
            "feasibility": "medium",
            "realism_score": 76,
            "claim_distinction_analysis": "The selected optical emission and reflected-energy receiving language is replaced by an acoustic carrier and echo receiver.",
            "doctrine_of_equivalents_risk": "The carrier physics differs, but both arrangements transmit energy and detect a reflection; legal equivalence remains fact dependent.",
            "related_claims_risk": "Other claims may recite generic transmitted energy or ranging sensors.",
            "bottom_line": "Plausible for moderate ranges where acoustic latency and multipath can be managed.",
        }
    )


def _apply_demo_edits(claim: str, edits: list[WorkaroundEdit]) -> str:
    result = claim
    for edit in edits:
        index = result.find(edit.removed_text)
        if index >= 0:
            result = result[:index] + edit.replacement_text + result[index + len(edit.removed_text):]
    return result


def _demo_filing_package(assembled_claim: str) -> FilingPackage:
    return FilingPackage.model_validate(
        {
            "invention_title": "Correlation-Based Acoustic Target Distance Estimation System",
            "invention_strategy": "Synthetic offline demonstration of a filing-readiness package linked to an accepted assembled claim.",
            "technical_differentiators": ["Acoustic transmit/receive front end", "Correlation-derived range proxy", "Calibrated distance-output interface"],
            "independent_claims": [{"label": "System claim 1", "claim_text": assembled_claim, "strategic_purpose": "Demonstrate the accepted assembled system concept.", "support_notes": "Synthetic content requires inventor and attorney review."}],
            "dependent_claims": [{"label": "Dependent claim 2", "claim_text": "2. The sensing system of claim 1, wherein the correlation circuit applies matched filtering to the synchronized samples.", "strategic_purpose": "Add a concrete coded-return processing embodiment.", "support_notes": "Add matched-filter structure, sample rates, and calibration disclosure."}],
            "abstract": "A synthetic demonstration of a system that emits a coded acoustic burst, correlates sampled return energy to derive a range proxy, and converts the proxy into target-distance information.",
            "field": "This demonstration relates generally to target sensing and distance estimation.",
            "background": "Existing systems can rely on a single sensing carrier or ranging architecture. The actual filing record must be supported by verified inventor facts and prior art.",
            "summary": "The demonstration coordinates an acoustic carrier, correlation processing, calibration, and a distance-output interface.",
            "detailed_description_outline": ["System overview", "Acoustic front end", "Synchronized sampling", "Correlation and proxy extraction", "Calibration and output validation"],
            "embodiments": ["Matched-filter acoustic embodiment", "Learned correlation-feature embodiment", "Multi-frequency confidence-fusion embodiment"],
            "alternative_implementations": ["Optical coded return", "Radar chirp correlation", "Learned return-feature embedding with independent calibration"],
            "drawing_recommendations": ["Overall block diagram", "Acoustic signal path", "Sampling and correlation pipeline", "Processing flow", "Calibration routine"],
            "support_matrix": [{"claim_element": "derive a range proxy from synchronized samples of received return energy", "specification_support": "Describe sample timing, transmitted-code correlation, peak or feature extraction, calibration, and conversion to distance.", "figure_support": "Sampling and correlation pipeline figure.", "gap_or_action": "Inventors must supply tested sample rates, correlation behavior, and calibration tolerances."}],
            "prior_art_dossier": ["Offline synthetic reference only; run a verified search."],
            "novelty_positions": ["Investigate whether the coordinated architecture and particular confidence/fusion logic are absent from verified references."],
            "nonobviousness_positions": ["Develop evidence for technical interaction and unexpected robustness rather than relying on mere aggregation."],
            "enablement_review": ["Provide working ranges, calibration procedures, processor requirements, and adverse-condition data."],
            "written_description_review": ["Add alternatives and parameter ranges actually possessed by the inventors."],
            "unresolved_blockers": ["No real prior-art search", "No inventor verification", "No experimental data"],
            "inventor_questions": ["What configurations have been built?", "Which performance ranges were measured?"],
            "attorney_questions": ["Which claim category and jurisdictional strategy is appropriate?", "What related applications or disclosures exist?"],
            "readiness_dimensions": [{"dimension": "Technical disclosure", "direction": "unknown", "detail": "The offline demo contains no inventor-supplied evidence."}, {"dimension": "Prior-art coverage", "direction": "unknown", "detail": "A live professional-quality search has not been completed."}],
            "legal_caution": "Synthetic drafting example only. It is not a patentability opinion and is not ready for filing.",
        }
    )
