from __future__ import annotations

import json
import stat
from pathlib import Path

import pytest

from patent_braker.config import AppSettings
from patent_braker.patent_source import PatentClaim, PatentDocument
from patent_braker import session_store, state as state_module
from patent_braker.schemas import ClaimAnalysis
from patent_braker.state import CaseStore
from tests.helpers import analysis, explanation, proposal


CLAIM = "1. A complete sensing system claim comprising an optical emitter, a detector, and a processor configured to calculate distance."


def configure_sessions(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    directory = tmp_path / "sessions"
    directory.mkdir(mode=0o700)
    monkeypatch.setattr(session_store, "sessions_directory", lambda: directory)
    monkeypatch.setattr(state_module, "sessions_directory", lambda: directory)
    return directory


def test_manual_case_and_public_payload(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    configure_sessions(tmp_path, monkeypatch)
    store = CaseStore(AppSettings(autosave_sessions=False))
    case = store.create_manual(CLAIM, "manual")
    assert case.claim_number == 1
    payload = store.public(case.id)
    assert payload["claim_text"] == CLAIM
    assert payload["patent"] is None
    assert payload["revision"] == 1


def test_select_claim_always_uses_full_reconstructed_text(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    configure_sessions(tmp_path, monkeypatch)
    full = "1. A system comprising: a first module; a second module; and a controller coupling the modules."
    patent = PatentDocument("https://patents.google.com/patent/US1", "T", "US1", "", (PatentClaim(1, full), PatentClaim(2, "2. The system of claim 1, wherein the controller is redundant.", (1,))))
    store = CaseStore(AppSettings(autosave_sessions=False))
    case = store.create_from_patent(patent)
    selected = store.select_claim(case.id, 1)
    assert selected.claim_text == full
    assert "a controller coupling" in selected.claim_text
    assert selected.revision == 1


def test_stale_worker_result_is_discarded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    configure_sessions(tmp_path, monkeypatch)
    patent = PatentDocument("https://patents.google.com/patent/US1", "T", "US1", "", (
        PatentClaim(1, CLAIM),
        PatentClaim(2, "2. The sensing system of claim 1, wherein the processor uses a lookup table.", (1,)),
    ))
    store = CaseStore(AppSettings(autosave_sessions=False))
    case = store.create_from_patent(patent)
    store.select_claim(case.id, 1)
    snap = store.snapshot(case.id)
    store.select_claim(case.id, 2)
    with pytest.raises(ValueError, match="changed while"):
        store.update_analysis(case.id, analysis(), expected_revision=snap.revision)


def test_demo_is_complete_offline_workflow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    configure_sessions(tmp_path, monkeypatch)
    store = CaseStore(AppSettings(autosave_sessions=False))
    case = store.create_demo()
    public = case.to_public()
    assert len(public["patent"]["claims"]) == 3
    assert len(public["analysis"]["components"]) >= 10
    assert len(public["analysis"]["broad_components"]) >= 3
    assert public["proposals_by_component"]["8"]
    assert public["component_spans"]["granular"]


def test_analysis_and_proposal_autosave_round_trip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    directory = configure_sessions(tmp_path, monkeypatch)
    store = CaseStore(AppSettings(autosave_sessions=True))
    case = store.create_manual(CLAIM)
    a = analysis(CLAIM, granular_count=5, broad_count=3)
    store.update_analysis(case.id, a, expected_revision=1)
    component_id = a.components[0].id
    index = store.add_proposal(case.id, component_id, proposal(component_id), expected_revision=1)
    assert index == 0
    files = list(directory.glob("*.json"))
    assert len(files) == 1
    assert stat.S_IMODE(files[0].stat().st_mode) == 0o600
    loaded = store.create_from_session(files[0])
    assert loaded.claim_text == CLAIM
    assert loaded.analysis is not None
    assert loaded.proposals_by_component[component_id][0].title == "Passive sensing alternative"


def test_proposal_history_bounded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    configure_sessions(tmp_path, monkeypatch)
    store = CaseStore(AppSettings(autosave_sessions=False))
    case = store.create_manual(CLAIM)
    a = analysis(CLAIM, granular_count=5, broad_count=3)
    store.update_analysis(case.id, a, expected_revision=1)
    cid = a.components[0].id
    for i in range(105):
        store.add_proposal(case.id, cid, proposal(cid, replacement=f"replacement mechanism number {i}"), expected_revision=1)
    values = store.snapshot(case.id).proposals_by_component[cid]
    assert len(values) == 100
    assert values[0].replacement_text.endswith("5")
    assert values[-1].replacement_text.endswith("104")


def test_explanation_cache_and_proposal_negative_index(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    configure_sessions(tmp_path, monkeypatch)
    store = CaseStore(AppSettings(autosave_sessions=False))
    case = store.create_demo()
    p = case.proposal(8, -1)
    assert p.title
    store.save_explanation(case.id, "8:0:combined", explanation(), expected_revision=1)
    assert store.snapshot(case.id).explanations["8:0:combined"].subject == "combined"


def test_recent_session_path_traversal_blocked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    configure_sessions(tmp_path, monkeypatch)
    store = CaseStore(AppSettings())
    with pytest.raises(ValueError, match="Invalid"):
        store.load_recent("../secret.json")
    with pytest.raises(ValueError, match="Invalid"):
        store.load_recent("not-json.txt")


def test_load_session_rejects_large_malformed_and_unsafe_payload(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    configure_sessions(tmp_path, monkeypatch)
    malformed = tmp_path / "bad.json"
    malformed.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError):
        session_store.load_session(malformed)
    unsafe = tmp_path / "unsafe.json"
    unsafe.write_text(json.dumps({"schema_version": 999, "claim_text": CLAIM}), encoding="utf-8")
    with pytest.raises(ValueError):
        session_store.load_session(unsafe)


def test_saved_project_clears_transient_workstream_job_ids(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    directory = configure_sessions(tmp_path, monkeypatch)
    store = CaseStore(AppSettings(autosave_sessions=False))
    case = store.create_demo()
    stream = next(iter(case.workstreams.values()))
    # Simulate an in-process provider job. It may be exposed to the current UI,
    # but it must not survive a save/reopen boundary.
    stream.active_job_ids = ["job_transient_123"]
    case.active_job_ids = ["job_transient_123"]
    target = directory / "transient-jobs.json"
    session_store.save_project_session(case.to_persisted(), claim_text=case.claim_text, target=target)

    raw = json.loads(target.read_text(encoding="utf-8"))
    assert raw["workstreams"][stream.id]["active_job_ids"] == []
    assert "active_job_ids" not in raw

    # Also verify defensive cleanup of a file created by an older release that
    # did serialize a stale job identifier inside a workstream.
    raw["workstreams"][stream.id]["active_job_ids"] = ["job_from_old_release"]
    target.write_text(json.dumps(raw), encoding="utf-8")
    loaded = store.create_from_session(target)
    assert loaded.workstreams[stream.id].active_job_ids == []
    assert loaded.active_job_ids == []


def test_large_claim_map_preserves_high_numbered_levers_in_one_workstream(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    configure_sessions(tmp_path, monkeypatch)
    store = CaseStore(AppSettings(autosave_sessions=False))
    case = store.create_manual(CLAIM)
    mapped = analysis(CLAIM, granular_count=54, broad_count=3)
    store.update_analysis(case.id, mapped, expected_revision=1)
    stream = store.create_workstream(
        case.id,
        name="High-numbered coordinated plan",
        component_ids=[50, 51, 54, 55],
        objective="Retain the system result while changing all selected limitations together.",
        constraints="Keep the selected source-language snapshot exact.",
    )
    assert stream.selected_component_ids == [50, 51, 54, 55]
    public = store.public(case.id)
    assert public["workstreams"][stream.id]["selected_component_ids"] == [50, 51, 54, 55]


def test_clear_recent_sessions_removes_saved_projects_only(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    directory = configure_sessions(tmp_path, monkeypatch)
    (directory / "one.json").write_text("{}", encoding="utf-8")
    (directory / "two.json").write_text("{}", encoding="utf-8")
    (directory / "keep.txt").write_text("keep", encoding="utf-8")
    store = CaseStore(AppSettings(autosave_sessions=False))

    result = store.clear_recent_sessions()

    assert result["removed_count"] == 2
    assert list(directory.glob("*.json")) == []
    assert (directory / "keep.txt").read_text(encoding="utf-8") == "keep"


def test_recent_projects_ignore_and_reject_symbolic_links(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    directory = configure_sessions(tmp_path, monkeypatch)
    store = CaseStore(AppSettings(autosave_sessions=False))
    case = store.create_demo()
    regular = directory / "regular.json"
    session_store.save_project_session(case.to_persisted(), claim_text=case.claim_text, target=regular)
    outside = tmp_path / "outside.json"
    session_store.save_project_session(case.to_persisted(), claim_text=case.claim_text, target=outside)
    linked = directory / "linked.json"
    linked.symlink_to(outside)

    recent = store.recent_sessions()
    assert [item["filename"] for item in recent] == ["regular.json"]
    with pytest.raises(ValueError, match="not a regular file"):
        store.load_recent("linked.json")
    with pytest.raises(ValueError, match="regular file"):
        session_store.load_project_session(linked)
