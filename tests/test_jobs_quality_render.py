from __future__ import annotations

import threading
import time

import pytest

from patent_braker.html_render import candidate_claim_text
from patent_braker.jobs import JobManager
from patent_braker.quality import evaluate_analysis_quality, proposal_similarity, word_count
from tests.helpers import analysis, component, proposal


CLAIM = (
    "1. A system comprising an optical emitter configured to transmit a coded pulse toward a target, "
    "a detector configured to receive a reflection, and a processor configured to calculate distance."
)


def wait_for(job, timeout=3.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if job.status not in {"queued", "running"}:
            return
        time.sleep(0.01)
    raise AssertionError("job did not finish")


def test_job_progress_completion_and_timing() -> None:
    manager = JobManager(max_workers=1)
    try:
        def work(report, cancel):
            report(20, "Stage one", "Detailed visible progress")
            time.sleep(0.03)
            report(80, "Stage two", "Almost ready")
            return {"ok": True}
        job = manager.submit(kind="test", title="Test", typical_seconds=(1, 3), hard_timeout_seconds=2, function=work)
        wait_for(job)
        public = job.public()
        assert public["status"] == "completed"
        assert public["progress"] == 100
        assert public["result"] == {"ok": True}
        assert "Detailed visible progress" in public["details"]
        assert public["elapsed_seconds"] >= 0
    finally:
        manager.shutdown()


def test_job_cancel_and_late_result_discard() -> None:
    manager = JobManager(max_workers=1)
    gate = threading.Event()
    try:
        def work(report, cancel):
            gate.set()
            time.sleep(0.08)
            return "late"
        job = manager.submit(kind="test", title="Test", typical_seconds=(1, 2), hard_timeout_seconds=2, function=work)
        assert gate.wait(1)
        assert manager.cancel(job.id)
        wait_for(job)
        assert job.status == "cancelled"
        assert job.result is None
        assert "discarded" in job.message.lower()
    finally:
        manager.shutdown()


def test_job_hard_timeout() -> None:
    manager = JobManager(max_workers=1)
    try:
        def work(report, cancel):
            time.sleep(0.15)
            return "late"
        job = manager.submit(kind="test", title="Test", typical_seconds=(0, 1), hard_timeout_seconds=0.05, function=work)
        wait_for(job)
        assert job.status == "failed"
        assert job.timeout_triggered is True
        assert job.result is None
        assert "safety window" in job.error
    finally:
        manager.shutdown()


def test_quality_gate_flags_clause_level_map() -> None:
    a = analysis(CLAIM, granular_count=3, broad_count=1)
    for item in a.components:
        item.exact_text = "an optical emitter configured to transmit a coded pulse toward a target"
    result = evaluate_analysis_quality(CLAIM, a)
    assert result.needs_refinement
    assert result.score < 78
    assert any("atomic" in issue.lower() for issue in result.issues)


def test_quality_gate_accepts_reasonable_map() -> None:
    a = analysis(CLAIM, granular_count=9, broad_count=3)
    result = evaluate_analysis_quality(CLAIM, a)
    assert 0 <= result.score <= 100
    assert word_count("coded pulse") == 2


def test_proposal_similarity() -> None:
    old = proposal(replacement="a passive optical receiver", mechanism="correlates ambient optical patterns")
    close = proposal(replacement="passive optical receiver", mechanism="correlates ambient optical pattern signals")
    far = proposal(replacement="an ultrasonic transducer", mechanism="measures acoustic echo delay")
    assert proposal_similarity(close, [old]) > proposal_similarity(far, [old])
    assert proposal_similarity(old, []) == 0.0


def test_candidate_claim_replaces_exact_occurrence_only() -> None:
    selected = component(1, "an optical emitter")
    p = proposal(1, replacement="a passive optical receiver")
    clean, warning = candidate_claim_text(CLAIM, selected, p)
    assert warning == ""
    assert "a passive optical receiver" in clean
    assert "an optical emitter" not in clean


def test_candidate_claim_alignment_warning() -> None:
    clean, warning = candidate_claim_text(CLAIM, component(1, "a turbine"), proposal(1))
    assert "UNALIGNED TARGET" in clean
    assert warning


def test_queued_job_does_not_show_a_running_timeout_countdown() -> None:
    manager = JobManager(max_workers=1)
    release = threading.Event()
    try:
        first = manager.submit(
            kind="blocking", title="Blocking", typical_seconds=(1, 2), hard_timeout_seconds=5,
            function=lambda report, cancel: release.wait(1),
        )
        end = time.monotonic() + 1
        while first.status == "queued" and time.monotonic() < end:
            time.sleep(0.005)
        second = manager.submit(
            kind="queued", title="Queued", typical_seconds=(1, 2), hard_timeout_seconds=5,
            function=lambda report, cancel: "done",
        )
        end = time.monotonic() + 1
        while second.status != "queued" and time.monotonic() < end:
            time.sleep(0.005)
        assert second.status == "queued"
        assert second.public()["hard_remaining_seconds"] is None
        release.set()
        wait_for(first)
        wait_for(second)
    finally:
        release.set()
        manager.shutdown()


def test_quality_coverage_does_not_count_formatting_whitespace() -> None:
    claim = "1. A system comprising:\n\n    an optical emitter;\n    a detector; and\n    a processor."
    a = analysis(claim, granular_count=5, broad_count=3)
    for item, exact in zip(a.components, ["A system", "an optical emitter", "a detector", "a processor", "comprising"]):
        item.exact_text = exact
    result = evaluate_analysis_quality(claim, a)
    assert 0 <= result.score <= 100
