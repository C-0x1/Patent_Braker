"""Bounded background jobs with explicit progress, timing, ETA, and cancellation state."""

from __future__ import annotations

import logging
import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Callable

LOGGER = logging.getLogger(__name__)


class JobCancelled(RuntimeError):
    pass


@dataclass(slots=True)
class Job:
    id: str
    kind: str
    title: str
    typical_min_seconds: int
    typical_max_seconds: int
    hard_timeout_seconds: int | None
    status: str = "queued"
    progress: int = 0
    stage: str = "Queued"
    message: str = "Waiting for an available worker."
    details: list[str] = field(default_factory=list)
    result: Any = None
    error: str = ""
    created_monotonic: float = field(default_factory=time.monotonic)
    started_monotonic: float | None = None
    finished_monotonic: float | None = None
    cancel_event: threading.Event = field(default_factory=threading.Event)
    lock: threading.RLock = field(default_factory=threading.RLock)
    timeout_triggered: bool = False
    on_finish: Callable[["Job"], None] | None = field(default=None, repr=False)
    finish_notified: bool = field(default=False, repr=False)

    def report(self, progress: int, stage: str, detail: str = "") -> None:
        with self.lock:
            if self.cancel_event.is_set():
                raise JobCancelled("Canceled by the user.")
            self.progress = max(self.progress, min(99, max(0, int(progress))))
            self.stage = str(stage)[:160]
            if detail:
                self.message = str(detail)[:1000]
                cleaned = " ".join(str(detail).split())[:1000]
                if cleaned and (not self.details or self.details[-1] != cleaned):
                    self.details.append(cleaned)
                    self.details = self.details[-30:]

    def public(self) -> dict[str, Any]:
        now = time.monotonic()
        with self.lock:
            start = self.started_monotonic or self.created_monotonic
            end = self.finished_monotonic or now
            elapsed = max(0.0, end - start)
            remaining: float | None = None
            if self.status in {"queued", "running"}:
                if self.progress >= 5:
                    projected = elapsed / max(0.05, self.progress / 100.0)
                    projected = max(float(self.typical_min_seconds), min(projected, float(self.typical_max_seconds) * 1.8))
                    remaining = max(0.0, projected - elapsed)
                else:
                    remaining = max(0.0, float(self.typical_max_seconds) - elapsed)
            finish_clock = ""
            if remaining is not None:
                finish_clock = (datetime.now() + timedelta(seconds=remaining)).astimezone().strftime("%I:%M:%S %p").lstrip("0")
            hard_remaining = None
            # The hard timer starts only when a worker starts, so queued time must not
            # make the UI imply that the running-operation safety window is expiring.
            if self.hard_timeout_seconds is not None and self.status == "running":
                running_elapsed = max(0.0, now - (self.started_monotonic or now))
                hard_remaining = max(0.0, self.hard_timeout_seconds - running_elapsed)
            return {
                "id": self.id,
                "kind": self.kind,
                "title": self.title,
                "status": self.status,
                "progress": self.progress,
                "stage": self.stage,
                "message": self.message,
                "details": list(self.details),
                "error": self.error,
                "result": self.result if self.status == "completed" else None,
                "elapsed_seconds": round(elapsed, 1),
                "typical_min_seconds": self.typical_min_seconds,
                "typical_max_seconds": self.typical_max_seconds,
                "estimated_remaining_seconds": round(remaining, 1) if remaining is not None else None,
                "estimated_finish_clock": finish_clock,
                "hard_timeout_seconds": self.hard_timeout_seconds,
                "hard_remaining_seconds": round(hard_remaining, 1) if hard_remaining is not None else None,
                "longer_than_typical": elapsed > self.typical_max_seconds and self.status in {"queued", "running"},
                "cancellation_requested": self.cancel_event.is_set(),
                "timeout_triggered": self.timeout_triggered,
            }


JobFunction = Callable[[Callable[[int, str, str], None], threading.Event], Any]
JobCreatedCallback = Callable[[Job], None]
JobFinishedCallback = Callable[[Job], None]


class JobManager:
    def __init__(self, max_workers: int = 4, max_jobs: int = 300):
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="patent-braker")
        self._jobs: dict[str, Job] = {}
        self._lock = threading.RLock()
        self._max_jobs = max_jobs

    def submit(
        self,
        *,
        kind: str,
        title: str,
        typical_seconds: tuple[int, int],
        hard_timeout_seconds: int | None,
        function: JobFunction,
        on_created: JobCreatedCallback | None = None,
        on_finish: JobFinishedCallback | None = None,
    ) -> Job:
        minimum, maximum = typical_seconds
        job = Job(
            id=secrets.token_urlsafe(18),
            kind=kind,
            title=title,
            typical_min_seconds=max(0, int(minimum)),
            typical_max_seconds=max(int(minimum), int(maximum)),
            hard_timeout_seconds=int(hard_timeout_seconds) if hard_timeout_seconds else None,
            on_finish=on_finish,
        )
        with self._lock:
            self._prune_locked()
            self._jobs[job.id] = job
        try:
            if on_created is not None:
                on_created(job)
        except Exception:
            with self._lock:
                self._jobs.pop(job.id, None)
            raise
        self._executor.submit(self._run, job, function)
        return job

    def _run(self, job: Job, function: JobFunction) -> None:
        with job.lock:
            if job.cancel_event.is_set():
                job.status = "cancelled"
                job.message = "Canceled before it started."
                job.finished_monotonic = time.monotonic()
                self._notify_finish(job)
                return
            job.status = "running"
            job.started_monotonic = time.monotonic()
            job.stage = "Starting"
            job.message = "The background worker has started."
        timer: threading.Timer | None = None
        if job.hard_timeout_seconds is not None:
            timer = threading.Timer(float(job.hard_timeout_seconds), self._expire, args=(job,))
            timer.daemon = True
            timer.start()
        try:
            result = function(job.report, job.cancel_event)
            with job.lock:
                if job.timeout_triggered:
                    job.result = None
                elif job.cancel_event.is_set():
                    job.status = "cancelled"
                    job.message = "Canceled. Any late result was discarded."
                    job.result = None
                else:
                    job.status = "completed"
                    job.progress = 100
                    job.stage = "Complete"
                    job.message = "Completed successfully."
                    job.result = result
        except JobCancelled as exc:
            with job.lock:
                if not job.timeout_triggered:
                    job.status = "cancelled"
                    job.message = str(exc) or "Canceled."
        except Exception as exc:  # noqa: BLE001 - sanitized upstream where appropriate
            with job.lock:
                if not job.timeout_triggered:
                    job.status = "failed"
                    job.error = str(exc)[:4000] or f"{exc.__class__.__name__}"
                    job.message = job.error
                    job.stage = "Stopped with an error"
        finally:
            if timer is not None:
                timer.cancel()
            with job.lock:
                if job.finished_monotonic is None:
                    job.finished_monotonic = time.monotonic()
            self._notify_finish(job)

    def _expire(self, job: Job) -> None:
        with job.lock:
            if job.status not in {"queued", "running"}:
                return
            job.timeout_triggered = True
            job.cancel_event.set()
            job.status = "failed"
            job.stage = "Stopped at the safety timeout"
            job.error = (
                f"This operation exceeded its {job.hard_timeout_seconds}-second safety window. "
                "Patent Braker discarded any late result. Check the technical details, network, API status, or provider availability, then retry."
            )
            job.message = job.error
            job.finished_monotonic = time.monotonic()
        self._notify_finish(job)

    def _notify_finish(self, job: Job) -> None:
        callback: JobFinishedCallback | None
        with job.lock:
            if job.finish_notified:
                return
            job.finish_notified = True
            callback = job.on_finish
        if callback is not None:
            try:
                callback(job)
            except Exception:  # pragma: no cover - defensive lifecycle isolation
                LOGGER.exception("Job lifecycle cleanup callback failed")

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def cancel(self, job_id: str) -> bool:
        job = self.get(job_id)
        if job is None:
            return False
        job.cancel_event.set()
        notify = False
        with job.lock:
            if job.status == "queued":
                job.status = "cancelled"
                job.message = "Canceled before it started."
                job.finished_monotonic = time.monotonic()
                notify = True
            elif job.status == "running":
                job.stage = "Cancellation requested"
                job.message = (
                    "The result will be discarded. A network call already in progress may take until its configured timeout to return."
                )
        if notify:
            self._notify_finish(job)
        return True

    def _prune_locked(self) -> None:
        if len(self._jobs) < self._max_jobs:
            return
        completed = sorted(
            (item for item in self._jobs.values() if item.status not in {"queued", "running"}),
            key=lambda item: item.finished_monotonic or item.created_monotonic,
        )
        for item in completed[: max(1, len(self._jobs) - self._max_jobs + 1)]:
            self._jobs.pop(item.id, None)

    def shutdown(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)
