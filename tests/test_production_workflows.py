from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.parse import urlparse

import pytest

from patent_braker.ai_service import AIService
from patent_braker.config import AppSettings
from patent_braker.jobs import JobManager
from patent_braker.patent_source import PatentClaim, PatentDocument
from patent_braker.project_logic import normalize_multi_proposal
from patent_braker.schemas import (
    DeepExplanation,
    PriorArtReference,
    PriorArtReport,
    StrategicIntelligenceReport,
)
from patent_braker.session_store import save_project_session
from patent_braker import session_store, state as state_module
from patent_braker.state import (
    CaseStore,
    _demo_filing_package,
    _demo_multi_proposal_acoustic,
    _demo_multi_proposal_timing,
)
from patent_braker.web_server import create_server
from tests.helpers import explanation


def configure_sessions(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    directory = tmp_path / "sessions"
    directory.mkdir(mode=0o700)
    monkeypatch.setattr(session_store, "sessions_directory", lambda: directory)
    monkeypatch.setattr(state_module, "sessions_directory", lambda: directory)
    return directory


def normalized_candidate(case, component_ids: list[int], variant: int = 0):
    if set(component_ids) == {8, 15}:
        proposal = _demo_multi_proposal_timing().model_copy(deep=True)
    elif set(component_ids) == {1, 5, 13, 14}:
        proposal = _demo_multi_proposal_acoustic().model_copy(deep=True)
    else:
        raise AssertionError(f"Unsupported test component set: {component_ids}")
    proposal.title = f"{proposal.title} · variant {variant + 1}"
    for index, edit in enumerate(proposal.edits, start=1):
        edit.replacement_text = f"{edit.replacement_text} with validated variant {variant + 1}-{index}"
    proposal.bottom_line = f"{proposal.bottom_line} Test variant {variant + 1}."
    normalized, candidate_claim, warnings = normalize_multi_proposal(
        case.claim_text, case.analysis, component_ids, proposal
    )
    return normalized, candidate_claim, warnings


def strategic_report(url: str = "https://patents.google.com/patent/US1234567A1/en") -> StrategicIntelligenceReport:
    return StrategicIntelligenceReport.model_validate(
        {
            "executive_summary": "A coordinated counsel and engineering review should separate carrier physics, sensing topology, and downstream result requirements.",
            "product_goal_interpretation": "Retain a robust distance estimate while widening the implementation design space.",
            "patent_assessments": [
                {
                    "source_url": url,
                    "publication_number": "US1234567A1",
                    "title": "Example sensing system",
                    "claim_focus": "Active emission, reflected-energy detection, and conversion of a measured signal into distance.",
                    "concern_alignment": "The intended product may retain the result while changing carrier physics and sensing topology.",
                    "high_attention_limitations": ["active optical emitter", "round-trip interval"],
                    "design_space_openings": ["passive geometry", "acoustic carrier"],
                    "evidence_gaps": ["current claim chart", "verified prosecution history"],
                }
            ],
            "cross_patent_patterns": [
                {
                    "pattern": "Distance is derived from a sensed physical proxy.",
                    "patents_involved": ["US1234567A1"],
                    "legal_significance": "Result language may be broader than one implementation mechanism.",
                    "engineering_implication": "Evaluate proxies other than optical time of flight.",
                }
            ],
            "recommended_workstreams": [
                {
                    "name": "Alternative carrier and geometry workstream",
                    "objective": "Retain distance output while changing the physical carrier and inference mechanism.",
                    "target_language_or_functions": ["optical emitter", "round-trip interval"],
                    "technical_direction": "Prototype acoustic ranging and passive stereo as distinct branches.",
                    "validation_plan": ["accuracy matrix", "latency test", "environmental robustness"],
                    "attorney_review_questions": ["Assess equivalents and related generic-ranging claims."],
                }
            ],
            "r_and_d_experiments": ["Compare stereo and acoustic error across representative environments."],
            "prior_art_search_directions": ["passive stereo distance estimation", "coded acoustic ranging"],
            "inventor_questions": ["Which alternatives have actually been reduced to practice?"],
            "attorney_questions": ["Which jurisdictions and continuations are commercially relevant?"],
            "evidence_gaps": ["Verified claim construction and complete family review."],
            "next_actions": ["Map the anchor claim and open two mixed-lever workstreams."],
            "legal_caution": "This is an issue-spotting and engineering-planning aid, not a legal opinion.",
        }
    )


def prior_art_report() -> PriorArtReport:
    return PriorArtReport.model_validate(
        {
            "search_scope": "Functional, structural, classification, citation, and non-patent-literature search directions for the accepted assembled claim.",
            "queries_run": ["stereo disparity target distance patent", "coded ultrasonic ranging prior art"],
            "references": [
                {
                    "title": "Example verified-reference placeholder",
                    "source_type": "patent",
                    "url": "https://patents.google.com/patent/US7654321B2/en",
                    "identifier": "US7654321B2",
                    "publication_date": "2010-01-01",
                    "priority_date": "2007-01-01",
                    "applicant_or_author": "Example assignee",
                    "summary": "Discloses a representative ranging architecture relevant to one feature group.",
                    "mapped_features": ["distance estimate", "coded ranging signal"],
                    "relevance": "high",
                    "novelty_concern": "May disclose part, but not necessarily all, of the coordinated combination.",
                    "verification_notes": "Open the primary patent record and verify claims, dates, family, and citations before reliance.",
                }
            ],
            "feature_to_reference_analysis": ["The example reference maps to coded ranging but not the complete accepted combination."],
            "possible_reference_combinations": ["Evaluate whether the ranging reference could be combined with a stereo-depth reference."],
            "missing_evidence": ["Foreign-language references", "product public-use evidence"],
            "follow_up_searches": ["CPC-based search for stereo ranging", "backward and forward citation review"],
            "search_limitations": "Automated discovery is non-exhaustive and requires primary-source verification and professional review.",
        }
    )


def test_mixed_lever_workstream_preserves_five_generation_history(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    configure_sessions(tmp_path, monkeypatch)
    store = CaseStore(AppSettings(autosave_sessions=False))
    case = store.create_demo()
    stream = store.create_workstream(
        case.id,
        name="Mixed optical-chain plan",
        component_ids=[1, 5, 13, 14],
        objective="Preserve distance output using a different physical carrier.",
        constraints="Retain environmental robustness.",
    )
    assert any(item.granularity == "granular" for item in case.selected_components(stream.selected_component_ids))
    assert any(item.granularity == "broad" for item in case.selected_components(stream.selected_component_ids))

    candidate_ids: list[str] = []
    for variant in range(5):
        proposal, candidate_claim, warnings = normalized_candidate(case, stream.selected_component_ids, variant)
        record = store.add_candidate(case.id, stream.id, proposal, candidate_claim, warnings, expected_revision=case.revision)
        candidate_ids.append(record.id)
    before = store.snapshot(case.id)
    assert len(before.workstream(stream.id).candidate_ids) == 5
    assert [before.candidate(item).generation_number for item in candidate_ids] == [1, 2, 3, 4, 5]
    original_snapshots = {item: list(before.candidate(item).selected_component_ids) for item in candidate_ids}

    updated = store.update_workstream(case.id, stream.id, component_ids=[8, 15], objective="Use passive geometric ranging.")
    assert updated.selected_component_ids == [8, 15]
    after_update = store.snapshot(case.id)
    assert {item: after_update.candidate(item).selected_component_ids for item in candidate_ids} == original_snapshots

    proposal, candidate_claim, warnings = normalized_candidate(after_update, [8, 15], 7)
    sixth = store.add_candidate(case.id, stream.id, proposal, candidate_claim, warnings, expected_revision=case.revision)
    assert sixth.generation_number == 6
    assert sixth.selected_component_ids == [8, 15]
    final = store.snapshot(case.id)
    assert len(final.workstream(stream.id).candidate_ids) == 6
    assert len(final.candidates) >= 8  # two seeded demo candidates + six generated in this plan


def test_conflict_assembly_preserves_surrounding_language_and_requires_resolution(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    configure_sessions(tmp_path, monkeypatch)
    store = CaseStore(AppSettings(autosave_sessions=False))
    case = store.create_demo()

    atomic_stream = store.create_workstream(case.id, name="Atomic emitter change", component_ids=[1])
    broad_stream = store.create_workstream(case.id, name="Broad illumination change", component_ids=[13])

    atomic_base = _demo_multi_proposal_acoustic().model_copy(deep=True)
    atomic_base.targeted_component_ids = [1]
    atomic_base.edits = [atomic_base.edits[0].model_copy(deep=True)]
    atomic_base.edits[0].component_ids = [1]
    atomic_base.edits[0].replacement_text = "a microwave radiator"
    atomic_base.coverage_explanation = ["Atomic emitter changed to microwave radiation."]
    atomic, atomic_claim, atomic_warnings = normalize_multi_proposal(case.claim_text, case.analysis, [1], atomic_base)
    atomic_record = store.add_candidate(case.id, atomic_stream.id, atomic, atomic_claim, atomic_warnings, expected_revision=case.revision)
    store.update_candidate_review(case.id, atomic_record.id, status="accepted")

    broad_base = _demo_multi_proposal_acoustic().model_copy(deep=True)
    broad_base.targeted_component_ids = [13]
    broad_base.edits = [broad_base.edits[0].model_copy(deep=True)]
    broad_base.edits[0].component_ids = [13]
    broad_base.edits[0].replacement_text = "a passive stereo imager configured to observe the target from separated viewpoints"
    broad_base.coverage_explanation = ["The complete active illumination chain becomes passive geometry."]
    broad, broad_claim, broad_warnings = normalize_multi_proposal(case.claim_text, case.analysis, [13], broad_base)
    broad_record = store.add_candidate(case.id, broad_stream.id, broad, broad_claim, broad_warnings, expected_revision=case.revision)
    store.update_candidate_review(case.id, broad_record.id, status="accepted")

    assembly = store.create_assembly(case.id, name="Explicit overlap test", candidate_ids=[atomic_record.id, broad_record.id])
    assert assembly.status == "needs_resolution"
    assert len(assembly.conflicts) == 1
    conflict = assembly.conflicts[0]
    atomic_option = next(item for item in conflict.options if item.candidate_id == atomic_record.id)
    assert "a microwave radiator configured to transmit a coded pulse toward a target" in atomic_option.replacement_text
    with pytest.raises(ValueError, match="Resolve every"):
        store.accept_assembly(case.id, assembly.id)

    resolved = store.resolve_assembly(
        case.id,
        assembly.id,
        conflict.id,
        resolution="candidate",
        candidate_id=atomic_record.id,
    )
    assert resolved.status == "ready"
    assert "a microwave radiator configured to transmit a coded pulse toward a target" in resolved.assembled_claim
    accepted = store.accept_assembly(case.id, assembly.id)
    assert accepted.accepted and accepted.status == "accepted"


def test_complete_project_round_trip_preserves_explanations_and_all_workspaces(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    directory = configure_sessions(tmp_path, monkeypatch)
    store = CaseStore(AppSettings(autosave_sessions=False))
    case = store.create_demo()
    record = store.add_strategic_report(
        case.id,
        patent_urls=["https://patents.google.com/patent/US1234567A1/en"],
        end_goal="Build a robust alternative ranging product while preserving accurate distance output.",
        infringement_concern="Avoid relying on active optical time-of-flight claim language.",
        must_preserve="Distance accuracy and control-interface compatibility.",
        constraints="Commodity processors and outdoor operation.",
        jurisdictions="United States",
        timing="Design review in 90 days",
        report=strategic_report(),
    )
    candidate_id = next(iter(case.candidates))
    store.save_candidate_explanation(case.id, f"{candidate_id}:combined", explanation(), expected_revision=case.revision)
    store.save_explanation(case.id, "8:0:combined", explanation(), expected_revision=case.revision)
    snapshot = store.snapshot(case.id)
    path = save_project_session(snapshot.to_persisted(), claim_text=snapshot.claim_text, target=directory / "complete.json")
    assert path.stat().st_mode & 0o077 == 0

    loaded = store.create_from_session(path)
    assert len(loaded.workstreams) == len(snapshot.workstreams)
    assert len(loaded.candidates) == len(snapshot.candidates)
    assert len(loaded.assemblies) == len(snapshot.assemblies)
    assert len(loaded.strategic_reports) == 1
    assert record.id in loaded.strategic_reports
    assert len(loaded.prior_art_reports) == len(snapshot.prior_art_reports)
    assert len(loaded.filing_packages) == len(snapshot.filing_packages)
    assert loaded.explanations["8:0:combined"].bottom_line
    assert loaded.candidate_explanations[f"{candidate_id}:combined"].bottom_line
    assert loaded.candidate(candidate_id).selected_component_ids == snapshot.candidate(candidate_id).selected_component_ids


def wait_job(manager: JobManager, job_id: str, timeout: float = 3.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        job = manager.get(job_id)
        if job is not None and job.status not in {"queued", "running"}:
            return job
        time.sleep(0.01)
    raise AssertionError("Timed out waiting for background job")


def test_job_lifecycle_callbacks_run_once_for_success_timeout_and_queued_cancel() -> None:
    manager = JobManager(max_workers=1)
    events: list[tuple[str, str]] = []
    try:
        success = manager.submit(
            kind="test",
            title="success",
            typical_seconds=(0, 1),
            hard_timeout_seconds=1,
            function=lambda report, cancel: {"ok": True},
            on_created=lambda job: events.append(("created", job.id)),
            on_finish=lambda job: events.append(("finished", job.id)),
        )
        assert wait_job(manager, success.id).status == "completed"

        timeout_job = manager.submit(
            kind="test",
            title="timeout",
            typical_seconds=(0, 1),
            hard_timeout_seconds=0.05,
            function=lambda report, cancel: (time.sleep(0.2), {"late": True})[1],
            on_created=lambda job: events.append(("created", job.id)),
            on_finish=lambda job: events.append(("finished", job.id)),
        )
        assert wait_job(manager, timeout_job.id).status == "failed"

        blocker = manager.submit(
            kind="test",
            title="blocker",
            typical_seconds=(0, 1),
            hard_timeout_seconds=2,
            function=lambda report, cancel: time.sleep(0.25),
        )
        queued = manager.submit(
            kind="test",
            title="queued",
            typical_seconds=(0, 1),
            hard_timeout_seconds=2,
            function=lambda report, cancel: {"unexpected": True},
            on_created=lambda job: events.append(("created", job.id)),
            on_finish=lambda job: events.append(("finished", job.id)),
        )
        assert manager.cancel(queued.id)
        assert wait_job(manager, queued.id).status == "cancelled"
        wait_job(manager, blocker.id)
        for job_id in (success.id, timeout_job.id, queued.id):
            assert events.count(("created", job_id)) == 1
            assert events.count(("finished", job_id)) == 1
    finally:
        manager.shutdown()


def test_consequential_context_is_exact_preserved_and_used_by_assembly(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    configure_sessions(tmp_path, monkeypatch)
    store = CaseStore(AppSettings(autosave_sessions=False))
    case = store.create_demo()

    proposal = _demo_multi_proposal_timing().model_copy(deep=True)
    normalized, candidate_claim, warnings = normalize_multi_proposal(
        case.claim_text, case.analysis, [8, 15], proposal
    )
    edit = normalized.edits[0]
    assert edit.uses_consequential_context is True
    assert edit.removed_text in case.claim_text
    assert "round-trip interval" not in candidate_claim
    assert "range proxy" in candidate_claim
    assert any("adjacent exact claim wording" in item for item in warnings)

    accepted = next(item for item in case.assemblies.values() if item.accepted)
    assert "round-trip interval" not in accepted.assembled_claim
    assert "coded acoustic burst" in accepted.assembled_claim
    assert "correlation circuit" in accepted.assembled_claim
    assert "range proxy" in accepted.assembled_claim
    assert any("independently generated alternatives" in item for item in accepted.warnings)


class LocalClient:
    def __init__(self, bootstrap_url: str, csrf: str):
        self.base = f"http://127.0.0.1:{urlparse(bootstrap_url).port}"
        jar = CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        self.csrf = csrf
        response = self.opener.open(bootstrap_url, timeout=5)
        assert response.status == 200
        response.read()

    def get(self, path: str):
        try:
            response = self.opener.open(self.base + path, timeout=10)
            return response.status, dict(response.headers), response.read()
        except urllib.error.HTTPError as exc:
            return exc.code, dict(exc.headers), exc.read()

    def post(self, path: str, payload: dict):
        request = urllib.request.Request(
            self.base + path,
            data=json.dumps(payload).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json", "X-Patent-Braker-CSRF": self.csrf},
        )
        try:
            response = self.opener.open(request, timeout=10)
            return response.status, dict(response.headers), response.read()
        except urllib.error.HTTPError as exc:
            return exc.code, dict(exc.headers), exc.read()


def live_client(settings: AppSettings | None = None):
    server, url = create_server(settings=settings or AppSettings(autosave_sessions=False))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, LocalClient(url, server.context.csrf_token)


def close_server(server, thread):
    server.shutdown()
    server.server_close()
    server.context.jobs.shutdown()
    thread.join(timeout=2)


def poll_http_job(client: LocalClient, job_id: str, timeout: float = 8.0) -> dict:
    deadline = time.monotonic() + timeout
    last = {}
    while time.monotonic() < deadline:
        status, _, body = client.get(f"/api/jobs/{job_id}")
        assert status == 200
        last = json.loads(body)
        if last["status"] not in {"queued", "running"}:
            return last
        time.sleep(0.03)
    raise AssertionError(f"Job did not complete: {last}")


def test_parallel_multi_workstream_generation_and_job_cleanup(monkeypatch: pytest.MonkeyPatch) -> None:
    counter = 0
    lock = threading.Lock()

    def fake_generate(self, claim_text, component_ids, analysis, prior_candidates, *, objective="", constraints="", progress=None):
        nonlocal counter
        with lock:
            variant = counter
            counter += 1
        if progress:
            progress(15, "Preparing coordinated candidate", "Mocked production regression path")
        time.sleep(0.15)
        holder = type("Holder", (), {"claim_text": claim_text, "analysis": analysis})
        result = normalized_candidate(holder, list(component_ids), variant)
        if progress:
            progress(98, "Candidate ready", "All selected mixed levers covered")
        return result

    monkeypatch.setattr(AIService, "generate_multi_workaround", fake_generate)
    server, thread, client = live_client()
    try:
        status, _, body = client.post("/api/cases/demo", {})
        assert status == 201
        case_id = json.loads(body)["case_id"]
        status, _, body = client.get(f"/api/cases/{case_id}")
        case = json.loads(body)
        streams = list(case["workstreams"].values())
        assert len(streams) >= 2
        responses = []
        for stream in streams[:2]:
            status, _, body = client.post(f"/api/cases/{case_id}/workstreams/{stream['id']}/generate", {})
            assert status == 202
            responses.append(json.loads(body)["job_id"])
        jobs = [poll_http_job(client, item) for item in responses]
        assert all(item["status"] == "completed" for item in jobs)
        status, _, body = client.get(f"/api/cases/{case_id}")
        updated = json.loads(body)
        assert updated["active_job_ids"] == []
        for stream in updated["workstreams"].values():
            assert stream["active_job_ids"] == []
        assert updated["counts"]["candidates"] >= 4
    finally:
        close_server(server, thread)


def test_strategic_prior_art_and_filing_routes_with_mocked_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    url = "https://patents.google.com/patent/US1234567A1/en"
    document = PatentDocument(
        source_url=url,
        title="Example sensing system",
        publication_number="US1234567A1",
        abstract="Example abstract",
        claims=(PatentClaim(1, "1. A complete sensing system comprising an optical emitter, a detector, a timer, and a processor configured to output distance."),),
    )

    monkeypatch.setattr("patent_braker.web_server.fetch_patent_document", lambda *args, **kwargs: document)
    monkeypatch.setattr(AIService, "build_strategic_intelligence", lambda self, patents, request, progress=None: strategic_report(url))
    monkeypatch.setattr(AIService, "discover_prior_art", lambda self, claim_text, **kwargs: prior_art_report())
    monkeypatch.setattr(AIService, "build_filing_package", lambda self, **kwargs: _demo_filing_package(kwargs["assembled_claim"]))

    server, thread, client = live_client()
    try:
        status, _, body = client.post(
            "/api/strategic/start",
            {
                "patent_urls": [url],
                "end_goal": "Develop a robust target-ranging product while retaining a usable distance output.",
                "infringement_concern": "Avoid active optical time-of-flight claim language.",
                "must_preserve": "Distance output",
                "constraints": "Outdoor operation",
                "jurisdictions": "United States",
                "timing": "Review in 90 days",
            },
        )
        assert status == 202
        strategy_job = poll_http_job(client, json.loads(body)["job_id"])
        assert strategy_job["status"] == "completed"
        strategy_case_id = strategy_job["result"]["case_id"]
        status, _, body = client.get(f"/api/cases/{strategy_case_id}")
        strategy_case = json.loads(body)
        assert strategy_case["counts"]["strategic_reports"] == 1
        assert strategy_case["claim_text"].startswith("1.")

        status, _, body = client.post("/api/cases/demo", {})
        case_id = json.loads(body)["case_id"]
        status, _, body = client.get(f"/api/cases/{case_id}")
        demo = json.loads(body)
        accepted_assembly = next(item for item in demo["assemblies"].values() if item["accepted"])

        status, _, body = client.post(
            f"/api/cases/{case_id}/prior-art/discover",
            {"basis": "assembly", "assembly_id": accepted_assembly["id"], "depth": "standard", "custom_focus": "Find closest mechanisms."},
        )
        assert status == 202
        prior_job = poll_http_job(client, json.loads(body)["job_id"])
        assert prior_job["status"] == "completed"
        report_id = prior_job["result"]["report_id"]

        manual = PriorArtReference(
            title="Manually supplied examiner reference",
            source_type="patent",
            url="https://patents.google.com/patent/US9999999B2/en",
            identifier="US9999999B2",
            publication_date="2020-01-01",
            priority_date="2017-01-01",
            applicant_or_author="Example",
            summary="A manually supplied reference preserved in project history.",
            mapped_features=["distance output"],
            relevance="medium",
            novelty_concern="Requires claim-by-claim verification.",
            verification_notes="Verify the primary record and family.",
        )
        status, _, body = client.post(
            f"/api/cases/{case_id}/prior-art/{report_id}/references",
            {"reference": manual.model_dump(mode="json")},
        )
        assert status == 201
        assert len(json.loads(body)["prior_art_report"]["report"]["references"]) == 2

        status, _, body = client.post(
            f"/api/cases/{case_id}/filing/build",
            {"assembly_id": accepted_assembly["id"], "prior_art_report_ids": [report_id], "user_context": "Draft for attorney review."},
        )
        assert status == 202
        filing_job = poll_http_job(client, json.loads(body)["job_id"])
        assert filing_job["status"] == "completed"
        filing_id = filing_job["result"]["filing_package_id"]

        status, _, body = client.post(
            f"/api/cases/{case_id}/filing/{filing_id}/revise",
            {"revision_request": "Expand alternative embodiments and strengthen the novelty distinctions."},
        )
        assert status == 202
        revision_job = poll_http_job(client, json.loads(body)["job_id"])
        assert revision_job["status"] == "completed"
        assert revision_job["result"]["version"] > filing_job["result"]["version"]

        status, _, body = client.get(f"/api/cases/{case_id}/export.md")
        assert status == 200
        markdown = body.decode("utf-8")
        assert "Design workstreams and immutable candidate history" in markdown
        assert "Prior-art evidence workspace" in markdown
        assert "Patentability & Filing-Readiness Packages" in markdown
    finally:
        close_server(server, thread)


def test_generation_uses_submission_snapshot_when_plan_changes_midflight(monkeypatch: pytest.MonkeyPatch) -> None:
    started = threading.Event()
    release = threading.Event()

    def delayed_generate(self, claim_text, component_ids, analysis, prior_candidates, *, objective="", constraints="", progress=None):
        started.set()
        assert release.wait(timeout=5), "test did not release the mocked generation"
        holder = type("Holder", (), {"claim_text": claim_text, "analysis": analysis})
        return normalized_candidate(holder, list(component_ids), 11)

    monkeypatch.setattr(AIService, "generate_multi_workaround", delayed_generate)
    server, thread, client = live_client()
    try:
        status, _, body = client.post("/api/cases/demo", {})
        assert status == 201
        case_id = json.loads(body)["case_id"]
        status, _, body = client.post(
            f"/api/cases/{case_id}/workstreams",
            {
                "name": "Snapshot-under-edit plan",
                "component_ids": [1, 5, 13, 14],
                "objective": "Original objective retained by the in-flight candidate.",
                "constraints": "Original constraints retained by the in-flight candidate.",
            },
        )
        assert status == 201
        stream = json.loads(body)["workstream"]

        status, _, body = client.post(f"/api/cases/{case_id}/workstreams/{stream['id']}/generate", {})
        assert status == 202
        job_id = json.loads(body)["job_id"]
        assert started.wait(timeout=3)

        status, _, body = client.post(
            f"/api/cases/{case_id}/workstreams/{stream['id']}/update",
            {
                "name": "Edited while generation runs",
                "component_ids": [8, 15],
                "objective": "A new objective for future candidates only.",
                "constraints": "New constraints for future candidates only.",
            },
        )
        assert status == 200
        release.set()
        job = poll_http_job(client, job_id)
        assert job["status"] == "completed"

        status, _, body = client.get(f"/api/cases/{case_id}")
        assert status == 200
        case = json.loads(body)
        current_stream = case["workstreams"][stream["id"]]
        assert current_stream["selected_component_ids"] == [8, 15]
        candidate = case["candidates"][job["result"]["candidate_id"]]
        assert candidate["selected_component_ids"] == [1, 5, 13, 14]
        assert candidate["objective_snapshot"] == "Original objective retained by the in-flight candidate."
        assert candidate["constraints_snapshot"] == "Original constraints retained by the in-flight candidate."
    finally:
        release.set()
        close_server(server, thread)


def test_repeated_generate_click_reuses_active_job_and_creates_one_candidate(monkeypatch: pytest.MonkeyPatch) -> None:
    started = threading.Event()
    release = threading.Event()

    def delayed_generate(self, claim_text, component_ids, analysis, prior_candidates, *, objective="", constraints="", progress=None):
        started.set()
        assert release.wait(timeout=5), "test did not release the mocked generation"
        holder = type("Holder", (), {"claim_text": claim_text, "analysis": analysis})
        return normalized_candidate(holder, list(component_ids), 12)

    monkeypatch.setattr(AIService, "generate_multi_workaround", delayed_generate)
    server, thread, client = live_client()
    try:
        status, _, body = client.post("/api/cases/demo", {})
        case_id = json.loads(body)["case_id"]
        status, _, body = client.post(
            f"/api/cases/{case_id}/workstreams",
            {"name": "One active job per plan", "component_ids": [1, 5, 13, 14]},
        )
        stream = json.loads(body)["workstream"]

        status, _, body = client.post(f"/api/cases/{case_id}/workstreams/{stream['id']}/generate", {})
        assert status == 202
        first = json.loads(body)
        assert started.wait(timeout=3)

        status, _, body = client.post(f"/api/cases/{case_id}/workstreams/{stream['id']}/generate", {})
        assert status == 202
        second = json.loads(body)
        assert second["job_id"] == first["job_id"]
        assert second["reused"] is True

        release.set()
        job = poll_http_job(client, first["job_id"])
        assert job["status"] == "completed"
        status, _, body = client.get(f"/api/cases/{case_id}")
        case = json.loads(body)
        assert len(case["workstreams"][stream["id"]]["candidate_ids"]) == 1
    finally:
        release.set()
        close_server(server, thread)


def test_concurrent_generate_requests_share_one_registered_job(monkeypatch: pytest.MonkeyPatch) -> None:
    started = threading.Event()
    release = threading.Event()

    def delayed_generate(self, claim_text, component_ids, analysis, prior_candidates, *, objective="", constraints="", progress=None):
        started.set()
        assert release.wait(timeout=5), "test did not release the mocked generation"
        holder = type("Holder", (), {"claim_text": claim_text, "analysis": analysis})
        return normalized_candidate(holder, list(component_ids), 13)

    monkeypatch.setattr(AIService, "generate_multi_workaround", delayed_generate)
    server, thread, client = live_client()
    try:
        status, _, body = client.post("/api/cases/demo", {})
        assert status == 201
        case_id = json.loads(body)["case_id"]
        status, _, body = client.post(
            f"/api/cases/{case_id}/workstreams",
            {"name": "Concurrent-click guard", "component_ids": [1, 5, 13, 14]},
        )
        assert status == 201
        stream_id = json.loads(body)["workstream"]["id"]
        endpoint = f"{client.base}/api/cases/{case_id}/workstreams/{stream_id}/generate"
        barrier = threading.Barrier(3)
        responses: list[tuple[int, dict]] = []
        response_lock = threading.Lock()

        def send() -> None:
            barrier.wait(timeout=3)
            request = urllib.request.Request(
                endpoint,
                data=b"{}",
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "X-Patent-Braker-CSRF": server.context.csrf_token,
                    "Cookie": f"pb_auth={server.context.auth_token}",
                },
            )
            with urllib.request.urlopen(request, timeout=10) as response:
                payload = json.loads(response.read())
                with response_lock:
                    responses.append((response.status, payload))

        callers = [threading.Thread(target=send) for _ in range(2)]
        for caller in callers:
            caller.start()
        barrier.wait(timeout=3)
        for caller in callers:
            caller.join(timeout=5)
            assert not caller.is_alive()

        assert [status for status, _ in responses] == [202, 202]
        assert len({payload["job_id"] for _, payload in responses}) == 1
        assert sorted(bool(payload.get("reused")) for _, payload in responses) == [False, True]
        assert started.wait(timeout=3)
        release.set()
        job_id = responses[0][1]["job_id"]
        job = poll_http_job(client, job_id)
        assert job["status"] == "completed"
        status, _, body = client.get(f"/api/cases/{case_id}")
        case = json.loads(body)
        assert len(case["workstreams"][stream_id]["candidate_ids"]) == 1
    finally:
        release.set()
        close_server(server, thread)


def test_late_prior_art_and_filing_results_are_rejected_after_claim_change(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    configure_sessions(tmp_path, monkeypatch)
    store = CaseStore(AppSettings(autosave_sessions=False))
    case = store.create_demo()
    revision = case.revision
    accepted = next(item for item in case.assemblies.values() if item.accepted)

    # Moving to another complete claim invalidates every in-flight result tied
    # to the earlier claim, even if the worker returns later.
    store.select_claim(case.id, 2)
    with pytest.raises(ValueError, match="changed while"):
        store.add_prior_art_report(
            case.id,
            basis="original_claim",
            assembly_id="",
            custom_focus="",
            depth="standard",
            report=prior_art_report(),
            expected_revision=revision,
        )
    with pytest.raises(ValueError, match="changed while"):
        store.add_filing_package(
            case.id,
            assembly_id=accepted.id,
            prior_art_report_ids=[],
            package=_demo_filing_package(accepted.assembled_claim),
            expected_revision=revision,
        )
