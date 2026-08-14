"""Private localhost HTTP application for the Patent Braker browser interface."""

from __future__ import annotations

import html
import json
import logging
import mimetypes
import secrets
import threading
from dataclasses import asdict
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, unquote, urlparse, urlsplit

from .ai_service import AIService
from .config import (
    AppSettings,
    ConfigurationError,
    api_key_status,
    load_settings,
    save_settings,
    validate_model_name,
)
from .constants import (
    APP_NAME,
    APP_SUBTITLE,
    APP_VERSION,
    LEGAL_NOTICE,
    MAX_REQUEST_BODY_BYTES,
    PATENT_HARD_TIMEOUT_SECONDS,
    PATENT_TYPICAL_LOAD_SECONDS,
)
from .html_render import candidate_claim_text
from .jobs import JobCancelled, JobManager
from .patent_source import fetch_patent_document
from .schemas import FilingPackage, PriorArtReference
from .state import CaseState, CaseStore
from .text_utils import claim_word_count, split_claim_for_atomic_analysis

LOGGER = logging.getLogger(__name__)
STATIC_ROOT = Path(__file__).resolve().parent / "web"


def _markdown_safe(value: object) -> str:
    """Neutralize Markdown/HTML control characters in exported untrusted text."""

    text = str(value).replace("\x00", "").replace("\\", "\\\\")
    text = html.escape(text, quote=False)
    text = text.replace("`", "\\`").replace("[", "\\[").replace("]", "\\]")
    safe_lines: list[str] = []
    for line in text.splitlines() or [""]:
        stripped = line.lstrip()
        if stripped.startswith(("#", ">", "- ", "* ", "+ ")):
            prefix = line[: len(line) - len(stripped)]
            line = prefix + "\\" + stripped
        safe_lines.append(line)
    return "\n".join(safe_lines)


class LocalAppContext:
    def __init__(self, settings: AppSettings | None = None):
        self.settings = settings or load_settings()
        self.jobs = JobManager(max_workers=4)
        self.cases = CaseStore(self.settings)
        # Serialize the small check-and-register window for one workstream's
        # candidate job. This prevents two simultaneous HTTP requests from both
        # observing "no active job" before either one is registered. Provider
        # work itself still runs asynchronously and different workstreams remain
        # parallel.
        self.workstream_generation_lock = threading.RLock()
        self.auth_token = secrets.token_urlsafe(32)
        self.csrf_token = secrets.token_urlsafe(32)
        self.shutdown_callback: Callable[[], None] | None = None

    def public_status(self) -> dict[str, Any]:
        key_ok, key_message = api_key_status()
        return {
            "app_name": APP_NAME,
            "subtitle": APP_SUBTITLE,
            "version": APP_VERSION,
            "model": self.settings.model,
            "api_key_ready": key_ok,
            "api_key_message": key_message,
            "legal_notice": LEGAL_NOTICE,
            "native_reader": True,
            "graphics_dependency": "none",
        }


class PatentBrakerHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, server_address: tuple[str, int], context: LocalAppContext):
        self.context = context
        super().__init__(server_address, make_handler(context))
        context.shutdown_callback = self.shutdown


def make_handler(context: LocalAppContext) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        server_version = f"PatentBrakerLocal/{APP_VERSION}"
        protocol_version = "HTTP/1.1"

        def log_message(self, format_string: str, *args: object) -> None:
            # URLs can contain the owner-local bootstrap token. Never log raw request targets.
            LOGGER.info("Local UI request: %s", format_string.split(" ", 1)[0])

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if not self._valid_host():
                return self._error(HTTPStatus.BAD_REQUEST, "Invalid localhost Host header.", auth=False)
            if parsed.path == "/health":
                return self._json({"ok": True, "version": APP_VERSION}, auth=False)
            if parsed.path == "/favicon.ico":
                return self._bytes(b"", "image/x-icon", status=HTTPStatus.NO_CONTENT, cache=True)
            if parsed.path == "/" and self._bootstrap(parse_qs(parsed.query)):
                return
            if not self._authenticated():
                return self._error(HTTPStatus.UNAUTHORIZED, "Open Patent Braker from the launcher URL.", auth=False)

            if parsed.path in {"/", "/index.html"} or parsed.path.startswith(("/patent/", "/workbench/", "/demo/")):
                return self._serve_index()
            if parsed.path.startswith("/assets/"):
                return self._serve_asset(parsed.path.removeprefix("/assets/"))
            if parsed.path == "/api/status":
                return self._json(context.public_status())
            if parsed.path == "/api/settings":
                return self._json(asdict(context.settings))
            if parsed.path == "/api/recent-sessions":
                return self._json({"sessions": context.cases.recent_sessions()})
            if parsed.path.startswith("/api/jobs/"):
                job_id = parsed.path.rsplit("/", 1)[-1]
                job = context.jobs.get(job_id)
                if job is None:
                    return self._error(HTTPStatus.NOT_FOUND, "That background task is no longer available.")
                return self._json(job.public())
            if parsed.path.startswith("/api/cases/") and parsed.path.endswith("/export.json"):
                case_id = parsed.path.split("/")[3]
                return self._export_json(case_id)
            if parsed.path.startswith("/api/cases/") and parsed.path.endswith("/export.md"):
                case_id = parsed.path.split("/")[3]
                return self._export_markdown(case_id)
            if parsed.path.startswith("/api/cases/"):
                case_id = parsed.path.split("/")[3]
                try:
                    payload = context.cases.public(case_id)
                except ValueError as exc:
                    return self._error(HTTPStatus.NOT_FOUND, str(exc))
                return self._json(payload)
            return self._error(HTTPStatus.NOT_FOUND, "Page not found.")

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if not self._valid_host():
                return self._error(HTTPStatus.BAD_REQUEST, "Invalid localhost Host header.", auth=False)
            if not self._authenticated():
                return self._error(HTTPStatus.UNAUTHORIZED, "Authentication required.", auth=False)
            if self.headers.get("X-Patent-Braker-CSRF", "") != context.csrf_token:
                return self._error(HTTPStatus.FORBIDDEN, "The local CSRF check failed. Reload Patent Braker and try again.")
            try:
                payload = self._read_json()
            except ValueError as exc:
                return self._error(HTTPStatus.BAD_REQUEST, str(exc))

            try:
                if parsed.path == "/api/patents/load":
                    return self._start_patent_load(payload)
                if parsed.path == "/api/strategic/start":
                    return self._start_strategic_intelligence(payload)
                if parsed.path == "/api/cases/manual":
                    state = context.cases.create_manual(str(payload.get("claim_text", "")), str(payload.get("source_url", "")))
                    return self._json({"case_id": state.id}, status=HTTPStatus.CREATED)
                if parsed.path == "/api/cases/demo":
                    state = context.cases.create_demo()
                    return self._json({"case_id": state.id}, status=HTTPStatus.CREATED)
                if parsed.path == "/api/cases/recent":
                    state = context.cases.load_recent(str(payload.get("filename", "")))
                    return self._json({"case_id": state.id}, status=HTTPStatus.CREATED)
                if parsed.path == "/api/recent-sessions/clear":
                    result = context.cases.clear_recent_sessions()
                    return self._json({"ok": True, **result})
                if parsed.path == "/api/connection-test":
                    return self._start_connection_test()
                if parsed.path == "/api/settings":
                    return self._update_settings(payload)
                if parsed.path == "/api/shutdown":
                    self._json({"ok": True, "message": "Patent Braker is stopping."})
                    callback = context.shutdown_callback
                    if callback is not None:
                        threading.Thread(target=callback, daemon=True).start()
                    return
                if parsed.path.startswith("/api/jobs/") and parsed.path.endswith("/cancel"):
                    job_id = parsed.path.split("/")[3]
                    if not context.jobs.cancel(job_id):
                        return self._error(HTTPStatus.NOT_FOUND, "That background task is no longer available.")
                    return self._json({"ok": True})
                if parsed.path.startswith("/api/cases/"):
                    return self._case_action(parsed.path, payload)
            except (ValueError, ConfigurationError) as exc:
                return self._error(HTTPStatus.BAD_REQUEST, str(exc))
            except Exception as exc:  # noqa: BLE001
                LOGGER.exception("Unexpected local UI request failure without body logging")
                return self._error(
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                    f"Patent Braker stopped this action ({exc.__class__.__name__}). No claim text or API response body was logged.",
                )
            return self._error(HTTPStatus.NOT_FOUND, "API action not found.")

        def _start_patent_load(self, payload: dict[str, Any]) -> None:
            url = str(payload.get("url", ""))

            def task(report, cancel_event):
                document = fetch_patent_document(
                    url,
                    timeout_seconds=context.settings.patent_timeout_seconds,
                    progress=report,
                    cancel_event=cancel_event,
                )
                report(96, "Building the native patent reader", "Creating responsive claim cards from the validated complete-claim records.")
                state = context.cases.create_from_patent(document)
                return {"case_id": state.id, "claim_count": len(document.claims)}

            job = context.jobs.submit(
                kind="patent_load",
                title="Loading and reconstructing the patent",
                typical_seconds=PATENT_TYPICAL_LOAD_SECONDS,
                hard_timeout_seconds=PATENT_HARD_TIMEOUT_SECONDS,
                function=task,
            )
            return self._json({"job_id": job.id}, status=HTTPStatus.ACCEPTED)

        def _case_action(self, path: str, payload: dict[str, Any]) -> None:
            parts = path.strip("/").split("/")
            if len(parts) < 4 or parts[0:2] != ["api", "cases"]:
                return self._error(HTTPStatus.NOT_FOUND, "Case action not found.")
            case_id = parts[2]
            state = context.cases.snapshot(case_id)

            # Legacy top-level actions remain supported for existing saved workflows.
            if len(parts) == 4:
                action = parts[3]
                if action == "select-claim":
                    claim_number = int(payload.get("claim_number", 0))
                    selected = context.cases.select_claim(case_id, claim_number)
                    job = self._submit_analysis(context.cases.snapshot(case_id))
                    return self._json({"case_id": selected.id, "job_id": job.id}, status=HTTPStatus.ACCEPTED)
                if action == "analyze":
                    job = self._submit_analysis(state)
                    return self._json({"job_id": job.id}, status=HTTPStatus.ACCEPTED)
                if action == "workarounds":
                    return self._submit_workaround(state, payload)
                if action == "explanations":
                    return self._submit_explanation(state, payload)
                if action == "workstreams":
                    component_ids = self._integer_list(payload.get("component_ids"), "component_ids", maximum=40)
                    stream = context.cases.create_workstream(
                        case_id,
                        name=str(payload.get("name", "")),
                        component_ids=component_ids,
                        objective=str(payload.get("objective", "")),
                        constraints=str(payload.get("constraints", "")),
                    )
                    return self._json({"workstream": stream.model_dump(mode="json")}, status=HTTPStatus.CREATED)
                if action == "assemblies":
                    candidate_ids = self._string_list(payload.get("candidate_ids"), "candidate_ids", maximum=100)
                    assembly = context.cases.create_assembly(
                        case_id, name=str(payload.get("name", "")), candidate_ids=candidate_ids
                    )
                    return self._json({"assembly": assembly.model_dump(mode="json")}, status=HTTPStatus.CREATED)

            if len(parts) == 6 and parts[3] == "workstreams":
                workstream_id, action = parts[4], parts[5]
                if action == "update":
                    component_ids = None
                    if "component_ids" in payload:
                        component_ids = self._integer_list(payload.get("component_ids"), "component_ids", maximum=40)
                    stream = context.cases.update_workstream(
                        case_id,
                        workstream_id,
                        name=str(payload["name"]) if "name" in payload else None,
                        component_ids=component_ids,
                        objective=str(payload["objective"]) if "objective" in payload else None,
                        constraints=str(payload["constraints"]) if "constraints" in payload else None,
                        status=str(payload["status"]) if "status" in payload else None,
                    )
                    return self._json({"workstream": stream.model_dump(mode="json")})
                if action == "generate":
                    return self._submit_multi_workaround(state, workstream_id)

            if len(parts) == 6 and parts[3] == "candidates":
                candidate_id, action = parts[4], parts[5]
                if action == "review":
                    candidate = context.cases.update_candidate_review(
                        case_id,
                        candidate_id,
                        status=str(payload["status"]) if "status" in payload else None,
                        notes=str(payload["notes"]) if "notes" in payload else None,
                    )
                    return self._json({"candidate": candidate.model_dump(mode="json")})
                if action == "explain":
                    return self._submit_multi_explanation(state, candidate_id, payload)

            if len(parts) == 6 and parts[3] == "assemblies":
                assembly_id, action = parts[4], parts[5]
                if action == "resolve":
                    assembly = context.cases.resolve_assembly(
                        case_id,
                        assembly_id,
                        str(payload.get("conflict_id", "")),
                        resolution=str(payload.get("resolution", "")),
                        candidate_id=str(payload.get("candidate_id", "")),
                        custom_text=str(payload.get("custom_text", "")),
                    )
                    return self._json({"assembly": assembly.model_dump(mode="json")})
                if action == "accept":
                    assembly = context.cases.accept_assembly(case_id, assembly_id)
                    return self._json({"assembly": assembly.model_dump(mode="json")})

            if len(parts) == 6 and parts[3] == "strategic" and parts[5] == "workstream":
                report_id = parts[4]
                component_ids = self._integer_list(payload.get("component_ids"), "component_ids", maximum=40)
                stream = context.cases.create_workstream_from_strategy(
                    case_id, report_id, int(payload.get("recommendation_index", -1)), component_ids
                )
                return self._json({"workstream": stream.model_dump(mode="json")}, status=HTTPStatus.CREATED)

            if len(parts) == 5 and parts[3:5] == ["prior-art", "discover"]:
                return self._submit_prior_art(state, payload)
            if len(parts) == 6 and parts[3] == "prior-art" and parts[5] == "references":
                reference = PriorArtReference.model_validate(payload.get("reference"))
                report = context.cases.add_manual_prior_art_reference(case_id, parts[4], reference)
                return self._json({"prior_art_report": report.model_dump(mode="json")}, status=HTTPStatus.CREATED)

            if len(parts) == 5 and parts[3:5] == ["filing", "build"]:
                return self._submit_filing_package(state, payload)
            if len(parts) == 6 and parts[3] == "filing" and parts[5] == "revise":
                return self._submit_filing_package(state, payload, parent_id=parts[4])

            return self._error(HTTPStatus.NOT_FOUND, "Case action not found.")

        @staticmethod
        def _integer_list(value: Any, name: str, *, maximum: int) -> list[int]:
            if not isinstance(value, list):
                raise ValueError(f"{name} must be a list.")
            result: list[int] = []
            for item in value:
                if isinstance(item, bool) or not isinstance(item, int):
                    raise ValueError(f"Every {name} item must be a whole number.")
                if item not in result:
                    result.append(item)
            if not result:
                raise ValueError(f"Select at least one item for {name}.")
            if len(result) > maximum:
                raise ValueError(f"{name} may contain at most {maximum} items.")
            return result

        @staticmethod
        def _string_list(value: Any, name: str, *, maximum: int, allow_empty: bool = False) -> list[str]:
            if not isinstance(value, list):
                raise ValueError(f"{name} must be a list.")
            result: list[str] = []
            for item in value:
                if not isinstance(item, str):
                    raise ValueError(f"Every {name} item must be text.")
                cleaned = item.strip()
                if cleaned and cleaned not in result:
                    result.append(cleaned)
            if not result and not allow_empty:
                raise ValueError(f"Provide at least one item for {name}.")
            if len(result) > maximum:
                raise ValueError(f"{name} may contain at most {maximum} items.")
            return result

        def _case_job_hooks(self, case_id: str, kind: str, *, scope_id: str = "") -> dict[str, Callable]:
            """Register and reliably clear case/workstream job pointers.

            Creation runs synchronously before a worker can start. Completion is
            idempotent and runs for success, failure, cancellation, and timeout.
            """

            def on_created(job):
                context.cases.set_job_id(case_id, kind, job.id, scope_id=scope_id)

            def on_finish(job):
                try:
                    context.cases.finish_job(case_id, job.id, scope_id=scope_id)
                except ValueError:
                    pass

            return {"on_created": on_created, "on_finish": on_finish}

        def _submit_analysis(self, state: CaseState):
            if not state.claim_text:
                raise ValueError("Select one complete numbered claim before analysis.")
            existing = context.jobs.get(state.analysis_job_id) if state.analysis_job_id else None
            if existing is not None and existing.status in {"queued", "running"}:
                return existing

            settings_snapshot = AppSettings.from_mapping(asdict(context.settings))

            def task(report, cancel_event):
                if cancel_event.is_set():
                    raise JobCancelled("Claim mapping was canceled.")
                service = AIService(settings_snapshot)
                analysis = service.analyze_claim(state.claim_text, progress=report)
                if cancel_event.is_set():
                    raise JobCancelled("Claim mapping was canceled; the late result was discarded.")
                context.cases.update_analysis(state.id, analysis, expected_revision=state.revision)
                return {
                    "case_id": state.id,
                    "atomic_count": len(analysis.components),
                    "broad_count": len(analysis.broad_components),
                    "quality_score": analysis.quality_score,
                }

            segment_count = len(split_claim_for_atomic_analysis(state.claim_text))
            word_total = claim_word_count(state.claim_text)
            staged = word_total > 140
            planned_sections = segment_count if staged else 1
            typical_max = min(1_500, 420 + max(0, planned_sections - 1) * 150)
            # Each accepted structured call can make one deliberate output-ceiling
            # expansion. A short claim may also switch from compact to staged mode,
            # while a staged section can receive one optional quality refinement.
            # The safety window therefore reflects bounded request slots rather than
            # the old one-request assumption.
            request_slots = (4 + planned_sections * 4) if not staged else (2 + planned_sections * 4)
            hard_timeout = min(3_600, max(900, settings_snapshot.timeout_seconds * min(request_slots, 18) + 180))
            job = context.jobs.submit(
                kind="claim_analysis",
                title="Mapping the complete claim from first principles",
                typical_seconds=(45, typical_max),
                hard_timeout_seconds=hard_timeout,
                function=task,
                **self._case_job_hooks(state.id, "analysis"),
            )
            return job

        def _submit_workaround(self, state: CaseState, payload: dict[str, Any]) -> None:
            component_id = int(payload.get("component_id", 0))
            component = state.selected_component(component_id)
            if state.analysis is None:
                raise ValueError("The claim map is not ready yet.")
            prior = [item.model_copy(deep=True) for item in state.proposals_by_component.get(component_id, [])]
            component = component.model_copy(deep=True)
            analysis = state.analysis.model_copy(deep=True)
            claim_text = state.claim_text
            settings_snapshot = AppSettings.from_mapping(asdict(context.settings))

            def task(report, cancel_event):
                service = AIService(settings_snapshot)
                proposal = service.generate_workaround(
                    claim_text,
                    component,
                    analysis,
                    prior,
                    progress=report,
                )
                if cancel_event.is_set():
                    raise JobCancelled("Candidate generation was canceled; the late result was discarded.")
                index = context.cases.add_proposal(state.id, component_id, proposal, expected_revision=state.revision)
                return {"case_id": state.id, "component_id": component_id, "proposal_index": index}

            job = context.jobs.submit(
                kind="workaround",
                title=f"Generating a distinct alternative for variable {component_id}",
                typical_seconds=(30, 180),
                hard_timeout_seconds=settings_snapshot.timeout_seconds * 4 + 60,
                function=task,
                **self._case_job_hooks(state.id, "workaround"),
            )
            return self._json({"job_id": job.id}, status=HTTPStatus.ACCEPTED)

        def _submit_explanation(self, state: CaseState, payload: dict[str, Any]) -> None:
            component_id = int(payload.get("component_id", 0))
            proposal_index = int(payload.get("proposal_index", -1))
            subject = str(payload.get("subject", "combined"))
            if subject not in {"removed", "inserted", "combined"}:
                raise ValueError("Explanation subject must be removed, inserted, or combined.")
            component = state.selected_component(component_id)
            proposal = state.proposal(component_id, proposal_index)
            cache_key = f"{component_id}:{proposal_index}:{subject}"
            cached = state.explanations.get(cache_key)
            if cached is not None:
                return self._json({"cached": True, "explanation": cached.model_dump(mode="json")})
            claim_text = state.claim_text
            component = component.model_copy(deep=True)
            proposal = proposal.model_copy(deep=True)
            settings_snapshot = AppSettings.from_mapping(asdict(context.settings))

            def task(report, cancel_event):
                service = AIService(settings_snapshot)
                explanation = service.explain_workaround(
                    claim_text,
                    component,
                    proposal,
                    subject,
                    progress=report,
                )
                if cancel_event.is_set():
                    raise JobCancelled("Deep comparison was canceled; the late result was discarded.")
                context.cases.save_explanation(state.id, cache_key, explanation, expected_revision=state.revision)
                return {"explanation": explanation.model_dump(mode="json")}

            job = context.jobs.submit(
                kind="deep_explanation",
                title="Building the methodical better/worse comparison",
                typical_seconds=(30, 180),
                hard_timeout_seconds=settings_snapshot.timeout_seconds * 2 + 45,
                function=task,
                **self._case_job_hooks(state.id, "explanation"),
            )
            return self._json({"job_id": job.id}, status=HTTPStatus.ACCEPTED)

        def _start_strategic_intelligence(self, payload: dict[str, Any]) -> None:
            urls = self._string_list(payload.get("patent_urls"), "patent_urls", maximum=8)
            end_goal = str(payload.get("end_goal", "")).strip()
            concern = str(payload.get("infringement_concern", "")).strip()
            if len(end_goal) < 20:
                raise ValueError("Describe the product, process, or portfolio outcome in at least 20 characters.")
            if len(concern) < 10:
                raise ValueError("Describe the infringement or claim-language concern in at least 10 characters.")
            request = {
                "end_goal": end_goal[:20000],
                "infringement_concern": concern[:20000],
                "must_preserve": str(payload.get("must_preserve", "")).strip()[:12000],
                "constraints": str(payload.get("constraints", "")).strip()[:12000],
                "jurisdictions": str(payload.get("jurisdictions", "")).strip()[:2000],
                "timing": str(payload.get("timing", "")).strip()[:2000],
                "team_context": str(payload.get("team_context", "")).strip()[:4000],
            }
            settings_snapshot = AppSettings.from_mapping(asdict(context.settings))

            def task(report, cancel_event):
                documents = []
                total = len(urls)
                for index, url in enumerate(urls, start=1):
                    if cancel_event.is_set():
                        raise JobCancelled("Strategic Patent Intelligence was canceled.")
                    base = 3 + int((index - 1) * 38 / total)
                    span = max(4, int(36 / total))

                    def patent_progress(value, stage, detail, *, base=base, span=span, index=index):
                        scaled = base + int(min(99, max(0, value)) * span / 100)
                        report(
                            scaled,
                            f"Reading patent {index} of {total}: {stage}",
                            detail,
                        )

                    documents.append(
                        fetch_patent_document(
                            url,
                            timeout_seconds=settings_snapshot.patent_timeout_seconds,
                            progress=patent_progress,
                            cancel_event=cancel_event,
                        )
                    )
                if cancel_event.is_set():
                    raise JobCancelled("Strategic Patent Intelligence was canceled.")
                report(42, "Preparing the legal and R&D brief", f"Linking {len(documents)} complete patent records to the stated end goal, preserved functions, constraints, jurisdictions, and timing.")
                service = AIService(settings_snapshot)

                def ai_progress(value, stage, detail):
                    report(42 + int(min(99, max(0, value)) * 54 / 100), stage, detail)

                strategic = service.build_strategic_intelligence(
                    [document.to_dict() for document in documents],
                    request,
                    progress=ai_progress,
                )
                if cancel_event.is_set():
                    raise JobCancelled("Strategic Patent Intelligence was canceled; the late result was discarded.")
                anchor = context.cases.create_from_patent(documents[0])
                first_claim = documents[0].claims[0] if documents[0].claims else None
                if first_claim is None:
                    raise ValueError("The first patent did not contain a reconstructable numbered claim.")
                context.cases.select_claim(anchor.id, first_claim.number)
                record = context.cases.add_strategic_report(
                    anchor.id,
                    patent_urls=urls,
                    end_goal=end_goal,
                    infringement_concern=concern,
                    must_preserve=request["must_preserve"],
                    constraints=request["constraints"],
                    jurisdictions=request["jurisdictions"],
                    timing=request["timing"],
                    report=strategic,
                )
                report(99, "Strategic workspace ready", "The report, evidence gaps, counsel questions, R&D experiments, and recommended workstreams are saved in a new project.")
                return {"case_id": anchor.id, "report_id": record.id}

            job = context.jobs.submit(
                kind="strategic_intelligence",
                title=f"Strategic Patent Intelligence · {len(urls)} patent{'s' if len(urls) != 1 else ''}",
                typical_seconds=(90, min(1_800, 360 + len(urls) * 120)),
                hard_timeout_seconds=min(3_600, settings_snapshot.timeout_seconds * 4 + len(urls) * PATENT_HARD_TIMEOUT_SECONDS + 240),
                function=task,
            )
            return self._json({"job_id": job.id}, status=HTTPStatus.ACCEPTED)

        def _submit_multi_workaround(self, state: CaseState, workstream_id: str) -> None:
            if state.analysis is None:
                raise ValueError("Map the complete claim before generating a coordinated alternative.")

            # Keep the active-job check and synchronous registration atomic. A
            # rapid double click and two concurrent HTTP threads therefore reuse
            # one generation job instead of producing duplicate candidates.
            with context.workstream_generation_lock:
                current_state = context.cases.snapshot(state.id)
                if current_state.analysis is None:
                    raise ValueError("Map the complete claim before generating a coordinated alternative.")
                stream = current_state.workstream(workstream_id).model_copy(deep=True)
                for active_job_id in stream.active_job_ids:
                    active_job = context.jobs.get(active_job_id)
                    if active_job is not None and active_job.status in {"queued", "running"}:
                        # Treat a rapid repeat click as the same request. Different
                        # workstreams may still run in parallel, while one plan has
                        # exactly one coordinated candidate generation at a time.
                        return self._json(
                            {"job_id": active_job.id, "reused": True},
                            status=HTTPStatus.ACCEPTED,
                        )
                components = current_state.selected_components(stream.selected_component_ids)
                prior = [current_state.candidate(item).model_copy(deep=True) for item in stream.candidate_ids[-100:]]
                analysis = current_state.analysis.model_copy(deep=True)
                claim_text = current_state.claim_text
                revision = current_state.revision
                settings_snapshot = AppSettings.from_mapping(asdict(context.settings))

                def task(report, cancel_event):
                    service = AIService(settings_snapshot)
                    proposal, candidate_claim, warnings = service.generate_multi_workaround(
                        claim_text,
                        list(stream.selected_component_ids),
                        analysis,
                        prior,
                        objective=stream.objective,
                        constraints=stream.constraints,
                        progress=report,
                    )
                    if cancel_event.is_set():
                        raise JobCancelled("Coordinated candidate generation was canceled; the late result was discarded.")
                    record = context.cases.add_candidate(
                        current_state.id,
                        stream.id,
                        proposal,
                        candidate_claim,
                        warnings,
                        expected_revision=revision,
                        component_ids_snapshot=list(stream.selected_component_ids),
                        objective_snapshot=stream.objective,
                        constraints_snapshot=stream.constraints,
                    )
                    return {
                        "case_id": current_state.id,
                        "workstream_id": stream.id,
                        "candidate_id": record.id,
                        "generation_number": record.generation_number,
                        "selected_component_count": len(components),
                    }

                job = context.jobs.submit(
                    kind="multi_workaround",
                    title=f"Generating candidate {len(stream.candidate_ids) + 1} · {stream.name}",
                    typical_seconds=(45, 420),
                    hard_timeout_seconds=min(1_800, settings_snapshot.timeout_seconds * 5 + 120),
                    function=task,
                    **self._case_job_hooks(current_state.id, "workaround", scope_id=stream.id),
                )
                return self._json({"job_id": job.id, "reused": False}, status=HTTPStatus.ACCEPTED)

        def _submit_multi_explanation(self, state: CaseState, candidate_id: str, payload: dict[str, Any]) -> None:
            subject = str(payload.get("subject", "combined"))
            if subject not in {"removed", "inserted", "combined"}:
                raise ValueError("Explanation subject must be removed, inserted, or combined.")
            candidate = state.candidate(candidate_id).model_copy(deep=True)
            key = f"{candidate_id}:{subject}"
            cached = state.candidate_explanations.get(key)
            if cached is not None:
                return self._json({"cached": True, "explanation": cached.model_dump(mode="json")})
            settings_snapshot = AppSettings.from_mapping(asdict(context.settings))
            revision = state.revision

            def task(report, cancel_event):
                service = AIService(settings_snapshot)
                explanation = service.explain_multi_candidate(state.claim_text, candidate, subject, progress=report)
                if cancel_event.is_set():
                    raise JobCancelled("Candidate comparison was canceled; the late result was discarded.")
                context.cases.save_candidate_explanation(
                    state.id, key, explanation, expected_revision=revision
                )
                return {"candidate_id": candidate_id, "explanation": explanation.model_dump(mode="json")}

            job = context.jobs.submit(
                kind="multi_explanation",
                title=f"Explaining candidate {candidate.generation_number} · {subject}",
                typical_seconds=(35, 240),
                hard_timeout_seconds=min(900, settings_snapshot.timeout_seconds * 3 + 60),
                function=task,
                **self._case_job_hooks(state.id, "explanation"),
            )
            return self._json({"job_id": job.id}, status=HTTPStatus.ACCEPTED)

        def _submit_prior_art(self, state: CaseState, payload: dict[str, Any]) -> None:
            basis = str(payload.get("basis", "original_claim"))
            assembly_id = str(payload.get("assembly_id", ""))
            custom_claim = str(payload.get("custom_claim", "")).strip()
            if basis == "original_claim":
                source_claim = state.claim_text
                source_context = f"Original claim {state.claim_number or ''} from {state.source_url or 'manual entry'}."
            elif basis == "assembly":
                assembly = state.assembly(assembly_id)
                source_claim = assembly.assembled_claim
                source_context = f"Assembled candidate '{assembly.name}' built from accepted workstream candidates."
            elif basis == "custom":
                source_claim = custom_claim
                source_context = "User-supplied custom invention/claim language."
            else:
                raise ValueError("Prior-art basis must be original_claim, assembly, or custom.")
            focus = str(payload.get("custom_focus", "")).strip()[:12000]
            depth = str(payload.get("depth", "standard"))
            settings_snapshot = AppSettings.from_mapping(asdict(context.settings))
            revision = state.revision

            def task(report, cancel_event):
                service = AIService(settings_snapshot)
                result = service.discover_prior_art(
                    source_claim,
                    custom_focus=focus,
                    depth=depth,
                    source_context=source_context,
                    progress=report,
                )
                if cancel_event.is_set():
                    raise JobCancelled("Prior-art discovery was canceled; the late result was discarded.")
                record = context.cases.add_prior_art_report(
                    state.id,
                    basis=basis,
                    assembly_id=assembly_id,
                    custom_focus=focus,
                    depth=depth,
                    report=result,
                    expected_revision=revision,
                )
                return {
                    "case_id": state.id,
                    "report_id": record.id,
                    "reference_count": len(record.report.references),
                    "non_exhaustive": True,
                }

            maximum = {"quick": 360, "standard": 720, "deep": 1_500}.get(depth, 720)
            job = context.jobs.submit(
                kind="prior_art",
                title=f"{depth.title()} prior-art evidence search",
                typical_seconds=(60, maximum),
                hard_timeout_seconds=min(2_400, settings_snapshot.timeout_seconds * 5 + maximum),
                function=task,
                **self._case_job_hooks(state.id, "prior_art"),
            )
            return self._json({"job_id": job.id}, status=HTTPStatus.ACCEPTED)

        def _submit_filing_package(
            self,
            state: CaseState,
            payload: dict[str, Any],
            *,
            parent_id: str = "",
        ) -> None:
            assembly_id = str(payload.get("assembly_id", ""))
            if parent_id:
                parent = state.filing_packages.get(parent_id)
                if parent is None:
                    raise ValueError("That filing-readiness version no longer exists.")
                if not assembly_id:
                    assembly_id = parent.assembly_id
                prior_ids = self._string_list(
                    payload.get("prior_art_report_ids", parent.prior_art_report_ids),
                    "prior_art_report_ids",
                    maximum=100,
                    allow_empty=True,
                )
                previous_package: FilingPackage | None = parent.package.model_copy(deep=True)
            else:
                prior_ids = self._string_list(
                    payload.get("prior_art_report_ids", []),
                    "prior_art_report_ids",
                    maximum=100,
                    allow_empty=True,
                )
                previous_package = None
            assembly = state.assembly(assembly_id)
            if not assembly.accepted:
                raise ValueError("Accept the assembled claim before building a filing-readiness package.")
            reports = []
            for report_id in prior_ids:
                record = state.prior_art_reports.get(report_id)
                if record is None:
                    raise ValueError("One selected prior-art report no longer exists.")
                reports.append(record.model_dump(mode="json"))
            candidate_summaries = [state.candidate(item).model_dump(mode="json") for item in assembly.candidate_ids]
            user_context = str(payload.get("user_context", "")).strip()[:20000]
            revision_request = str(payload.get("revision_request", "")).strip()[:20000]
            if parent_id and not revision_request:
                raise ValueError("Describe what should improve, or choose one of the suggested revision actions.")
            settings_snapshot = AppSettings.from_mapping(asdict(context.settings))
            revision = state.revision

            def task(report, cancel_event):
                service = AIService(settings_snapshot)
                package = service.build_filing_package(
                    assembled_claim=assembly.assembled_claim,
                    candidate_summaries=candidate_summaries,
                    prior_art_reports=reports,
                    user_context=user_context,
                    previous_package=previous_package,
                    revision_request=revision_request,
                    progress=report,
                )
                if cancel_event.is_set():
                    raise JobCancelled("Filing-readiness drafting was canceled; the late result was discarded.")
                record = context.cases.add_filing_package(
                    state.id,
                    assembly_id=assembly.id,
                    prior_art_report_ids=prior_ids,
                    package=package,
                    parent_id=parent_id,
                    revision_request=revision_request,
                    expected_revision=revision,
                )
                return {"case_id": state.id, "filing_package_id": record.id, "version": record.version}

            job = context.jobs.submit(
                kind="filing_package_revision" if parent_id else "filing_package",
                title="Revising Patentability & Filing-Readiness Package" if parent_id else "Building Patentability & Filing-Readiness Package",
                typical_seconds=(90, 1_200),
                hard_timeout_seconds=min(3_600, settings_snapshot.timeout_seconds * 6 + 300),
                function=task,
                **self._case_job_hooks(state.id, "filing"),
            )
            return self._json({"job_id": job.id}, status=HTTPStatus.ACCEPTED)

        def _start_connection_test(self) -> None:
            settings_snapshot = AppSettings.from_mapping(asdict(context.settings))

            def task(report, cancel_event):
                service = AIService(settings_snapshot)
                result = service.test_connection(progress=report)
                if cancel_event.is_set():
                    raise JobCancelled("Connection test canceled; the late result was discarded.")
                return {"message": result}

            job = context.jobs.submit(
                kind="connection_test",
                title="Testing OpenAI connectivity",
                typical_seconds=(5, 35),
                hard_timeout_seconds=settings_snapshot.timeout_seconds + 20,
                function=task,
            )
            return self._json({"job_id": job.id}, status=HTTPStatus.ACCEPTED)

        def _update_settings(self, payload: dict[str, Any]) -> None:
            model_value = payload.get("model", context.settings.model)
            if not isinstance(model_value, str):
                raise ValueError("Model must be a text value.")
            model = validate_model_name(model_value)

            def bounded_integer(name: str, current: int, minimum: int, maximum: int) -> int:
                value = payload.get(name, current)
                if isinstance(value, bool) or not isinstance(value, int):
                    raise ValueError(f"{name} must be a whole number between {minimum} and {maximum}.")
                return min(maximum, max(minimum, value))

            timeout = bounded_integer("timeout_seconds", context.settings.timeout_seconds, 30, 600)
            tokens = bounded_integer("max_output_tokens", context.settings.max_output_tokens, 1_000, 32_000)
            patent_timeout = bounded_integer(
                "patent_timeout_seconds", context.settings.patent_timeout_seconds, 20, 180
            )
            autosave_value = payload.get("autosave_sessions", context.settings.autosave_sessions)
            if not isinstance(autosave_value, bool):
                raise ValueError("autosave_sessions must be true or false.")

            context.settings.model = model
            context.settings.timeout_seconds = timeout
            context.settings.max_output_tokens = tokens
            context.settings.patent_timeout_seconds = patent_timeout
            context.settings.autosave_sessions = autosave_value
            save_settings(context.settings)
            return self._json({"ok": True, "settings": asdict(context.settings)})

        def _export_json(self, case_id: str) -> None:
            try:
                state = context.cases.snapshot(case_id)
            except ValueError as exc:
                return self._error(HTTPStatus.NOT_FOUND, str(exc))
            payload = {
                "format": "Patent Braker engineering record",
                "version": APP_VERSION,
                "exported_case": state.to_public(),
                "legal_notice": LEGAL_NOTICE,
            }
            data = (json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
            name = f"Patent_Braker_case_{state.claim_number or 'claim'}.json"
            return self._bytes(data, "application/json; charset=utf-8", attachment=name)

        def _export_markdown(self, case_id: str) -> None:
            try:
                state = context.cases.snapshot(case_id)
            except ValueError as exc:
                return self._error(HTTPStatus.NOT_FOUND, str(exc))
            lines = [
                f"# Patent Braker engineering record — Claim {state.claim_number or ''}".rstrip(),
                "",
                f"Source: {_markdown_safe(state.source_url or 'Manual claim entry')}",
                "",
                "## Original claim",
                "",
                _markdown_safe(state.claim_text),
                "",
            ]
            if state.analysis is not None:
                lines.extend(
                    [
                        "## First-principles overview",
                        "",
                        _markdown_safe(state.analysis.plain_language_summary),
                        "",
                        f"Intended result: {_markdown_safe(state.analysis.intended_result)}",
                        "",
                        f"Local map quality: {state.analysis.quality_score}/100",
                        "",
                        "## Design levers",
                        "",
                    ]
                )
                for component in [*state.analysis.components, *state.analysis.broad_components]:
                    lines.extend(
                        [
                            f"### {component.id}. {_markdown_safe(component.short_name)} ({component.granularity})",
                            "",
                            f"Exact language: {_markdown_safe(component.exact_text)}",
                            "",
                            _markdown_safe(component.first_principles_function),
                            "",
                            f"Design lever: {_markdown_safe(component.design_lever)}",
                            "",
                        ]
                    )
                    for index, proposal in enumerate(state.proposals_by_component.get(component.id, []), start=1):
                        candidate, warning = candidate_claim_text(state.claim_text, component, proposal)
                        lines.extend(
                            [
                                f"#### Alternative {index}: {_markdown_safe(proposal.title)}",
                                "",
                                f"Replacement: {_markdown_safe(proposal.replacement_text)}",
                                "",
                                f"Candidate claim: {_markdown_safe(candidate)}",
                                "",
                                f"Technical mechanism: {_markdown_safe(proposal.technical_mechanism)}",
                                "",
                                f"Result equivalence: {_markdown_safe(proposal.result_equivalence)}",
                                "",
                                f"Bottom line: {_markdown_safe(proposal.bottom_line)}",
                                "",
                            ]
                        )
                        if warning:
                            lines.extend([f"Alignment warning: {_markdown_safe(warning)}", ""])
            if state.workstreams:
                lines.extend(["## Design workstreams and immutable candidate history", ""])
                for stream in sorted(state.workstreams.values(), key=lambda item: item.created_at):
                    lines.extend(
                        [
                            f"### {_markdown_safe(stream.name)}",
                            "",
                            f"Status: {_markdown_safe(stream.status)}",
                            "",
                            f"Current selected lever IDs: {_markdown_safe(', '.join(str(item) for item in stream.selected_component_ids))}",
                            "",
                            f"Objective: {_markdown_safe(stream.objective or 'Not specified')}",
                            "",
                            f"Constraints: {_markdown_safe(stream.constraints or 'Not specified')}",
                            "",
                        ]
                    )
                    records = [state.candidates[item] for item in stream.candidate_ids if item in state.candidates]
                    if not records:
                        lines.extend(["No candidates generated for this workstream.", ""])
                    for candidate in sorted(records, key=lambda item: item.generation_number):
                        proposal = candidate.proposal
                        lines.extend(
                            [
                                f"#### Candidate {candidate.generation_number}: {_markdown_safe(proposal.title)}",
                                "",
                                f"Review status: {_markdown_safe(candidate.status)}",
                                "",
                                f"Generated: {_markdown_safe(candidate.created_at)}",
                                "",
                                f"Immutable lever snapshot: {_markdown_safe(', '.join(str(item) for item in candidate.selected_component_ids))}",
                                "",
                                f"Objective snapshot: {_markdown_safe(candidate.objective_snapshot or 'Not specified')}",
                                "",
                                f"Constraints snapshot: {_markdown_safe(candidate.constraints_snapshot or 'Not specified')}",
                                "",
                                f"Feasibility: {_markdown_safe(proposal.feasibility)}; AI-estimated realism: {proposal.realism_score}/100",
                                "",
                                "Edits:",
                                "",
                            ]
                        )
                        for edit in proposal.edits:
                            lines.extend(
                                [
                                    f"- Lever IDs {_markdown_safe(', '.join(str(item) for item in edit.component_ids))}",
                                    f"  - Removed: {_markdown_safe(edit.removed_text)}",
                                    f"  - Replacement: {_markdown_safe(edit.replacement_text)}",
                                    f"  - Rationale: {_markdown_safe(edit.rationale)}",
                                    f"  - Implementation note: {_markdown_safe(edit.implementation_note)}",
                                ]
                            )
                        lines.extend(
                            [
                                "",
                                "Candidate claim:",
                                "",
                                _markdown_safe(candidate.candidate_claim),
                                "",
                                f"Technical mechanism: {_markdown_safe(proposal.technical_mechanism)}",
                                "",
                                f"Result equivalence: {_markdown_safe(proposal.result_equivalence)}",
                                "",
                                f"Literal-language distinction: {_markdown_safe(proposal.claim_distinction_analysis)}",
                                "",
                                f"Doctrine-of-equivalents caution: {_markdown_safe(proposal.doctrine_of_equivalents_risk)}",
                                "",
                                f"Related-claims caution: {_markdown_safe(proposal.related_claims_risk)}",
                                "",
                                f"Bottom line: {_markdown_safe(proposal.bottom_line)}",
                                "",
                                f"Review notes: {_markdown_safe(candidate.review_notes or 'None')}",
                                "",
                            ]
                        )
                        if candidate.alignment_warnings:
                            lines.extend(["Alignment warnings:", "", *[f"- {_markdown_safe(item)}" for item in candidate.alignment_warnings], ""])

            if state.assemblies:
                lines.extend(["## Claim assemblies", ""])
                for assembly in sorted(state.assemblies.values(), key=lambda item: item.created_at):
                    lines.extend(
                        [
                            f"### {_markdown_safe(assembly.name)}",
                            "",
                            f"Status: {_markdown_safe(assembly.status)}; accepted: {'yes' if assembly.accepted else 'no'}",
                            "",
                            f"Source candidate IDs: {_markdown_safe(', '.join(assembly.candidate_ids))}",
                            "",
                            "Assembled claim:",
                            "",
                            _markdown_safe(assembly.assembled_claim),
                            "",
                        ]
                    )
                    for conflict in assembly.conflicts:
                        lines.extend(
                            [
                                f"#### Conflict {_markdown_safe(conflict.id)}",
                                "",
                                f"Original text: {_markdown_safe(conflict.original_text)}",
                                "",
                                f"Resolution: {_markdown_safe(conflict.resolution)}",
                                "",
                                f"Resolved text: {_markdown_safe(conflict.resolved_text or 'Not separately stored')}",
                                "",
                            ]
                        )

            if state.strategic_reports:
                lines.extend(["## Strategic Patent Intelligence", ""])
                for record in sorted(state.strategic_reports.values(), key=lambda item: item.created_at):
                    report = record.report
                    lines.extend(
                        [
                            f"### {_markdown_safe(report.executive_summary[:120] or 'Strategic report')}",
                            "",
                            f"End goal: {_markdown_safe(record.end_goal)}",
                            "",
                            f"Concern: {_markdown_safe(record.infringement_concern)}",
                            "",
                            f"Executive summary: {_markdown_safe(report.executive_summary)}",
                            "",
                            "Design-space openings:",
                            "",
                            *[f"- {_markdown_safe(item)}" for item in report.design_space_openings],
                            "",
                            "Recommended workstreams:",
                            "",
                        ]
                    )
                    for item in report.recommended_workstreams:
                        lines.extend(
                            [
                                f"- {_markdown_safe(item.name)} — {_markdown_safe(item.objective)}",
                                f"  - Technical direction: {_markdown_safe(item.technical_direction)}",
                                f"  - Why it matters: {_markdown_safe(item.why_it_matters)}",
                            ]
                        )
                    lines.extend(["", "Evidence gaps:", "", *[f"- {_markdown_safe(item)}" for item in report.evidence_gaps], ""])

            if state.prior_art_reports:
                lines.extend(["## Prior-art evidence workspace", ""])
                for record in sorted(state.prior_art_reports.values(), key=lambda item: item.created_at):
                    report = record.report
                    lines.extend(
                        [
                            f"### {_markdown_safe(record.depth.title())} discovery — {_markdown_safe(record.created_at)}",
                            "",
                            f"Search scope: {_markdown_safe(report.search_scope)}",
                            "",
                            "Non-exhaustive: yes — this workspace records evidence leads and explicit search limitations; it is not a complete professional search.",
                            "",
                            "Queries run:",
                            "",
                            *[f"- {_markdown_safe(item)}" for item in report.queries_run],
                            "",
                        ]
                    )
                    for reference in report.references:
                        lines.extend(
                            [
                                f"#### {_markdown_safe(reference.title)}",
                                "",
                                f"Identifier: {_markdown_safe(reference.identifier or 'Not recorded')}",
                                "",
                                f"URL: {_markdown_safe(reference.url)}",
                                "",
                                f"Publication date: {_markdown_safe(reference.publication_date or 'Not verified')}",
                                "",
                                f"Summary: {_markdown_safe(reference.summary)}",
                                "",
                                f"Relevance: {_markdown_safe(reference.relevance)}",
                                "",
                                f"Verification note: {_markdown_safe(reference.verification_notes)}",
                                "",
                            ]
                        )
                    lines.extend(["Missing evidence:", "", *[f"- {_markdown_safe(item)}" for item in report.missing_evidence], ""])

            if state.filing_packages:
                lines.extend(["## Patentability & Filing-Readiness Packages", ""])
                for record in sorted(state.filing_packages.values(), key=lambda item: item.version):
                    package = record.package
                    lines.extend(
                        [
                            f"### Version {record.version}: {_markdown_safe(package.invention_title)}",
                            "",
                            f"Parent version ID: {_markdown_safe(record.parent_id or 'None')}",
                            "",
                            f"Revision request: {_markdown_safe(record.revision_request or 'Initial build')}",
                            "",
                            f"Invention strategy: {_markdown_safe(package.invention_strategy)}",
                            "",
                            "Independent claims:",
                            "",
                        ]
                    )
                    for draft in package.independent_claims:
                        lines.extend([f"#### {_markdown_safe(draft.label)}", "", _markdown_safe(draft.claim_text), "", f"Purpose: {_markdown_safe(draft.strategic_purpose)}", ""])
                    lines.extend(["Dependent claims:", ""])
                    for draft in package.dependent_claims:
                        lines.extend([f"- {_markdown_safe(draft.label)}: {_markdown_safe(draft.claim_text)}", f"  - Purpose: {_markdown_safe(draft.strategic_purpose)}"])
                    lines.extend(
                        [
                            "",
                            f"Abstract: {_markdown_safe(package.abstract)}",
                            "",
                            f"Field: {_markdown_safe(package.field)}",
                            "",
                            f"Background: {_markdown_safe(package.background)}",
                            "",
                            f"Summary: {_markdown_safe(package.summary)}",
                            "",
                            "Unresolved blockers:",
                            "",
                            *[f"- {_markdown_safe(item)}" for item in package.unresolved_blockers],
                            "",
                            "Attorney-review questions:",
                            "",
                            *[f"- {_markdown_safe(item)}" for item in package.attorney_questions],
                            "",
                            f"Legal caution: {_markdown_safe(package.legal_caution)}",
                            "",
                        ]
                    )

            if state.activity:
                lines.extend(["## Project activity", ""])
                for event in state.activity:
                    lines.append(f"- {_markdown_safe(event.created_at)} — {_markdown_safe(event.title)}: {_markdown_safe(event.detail)}")
                lines.append("")

            lines.extend(["---", "", LEGAL_NOTICE, ""])
            data = "\n".join(lines).encode("utf-8")
            name = f"Patent_Braker_case_{state.claim_number or 'claim'}.md"
            return self._bytes(data, "text/markdown; charset=utf-8", attachment=name)

        def _bootstrap(self, query: dict[str, list[str]]) -> bool:
            supplied = (query.get("token") or [""])[0]
            if not supplied or not secrets.compare_digest(supplied, context.auth_token):
                return False
            self.send_response(HTTPStatus.SEE_OTHER)
            self._security_headers()
            self.send_header("Cache-Control", "no-store")
            self.send_header("Pragma", "no-cache")
            self.send_header(
                "Set-Cookie",
                f"pb_auth={context.auth_token}; Path=/; HttpOnly; SameSite=Strict; Max-Age=43200",
            )
            self.send_header("Location", "/")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return True

        def _authenticated(self) -> bool:
            raw = self.headers.get("Cookie", "")
            cookie = SimpleCookie()
            try:
                cookie.load(raw)
            except Exception:
                return False
            value = cookie.get("pb_auth")
            return bool(value and secrets.compare_digest(value.value, context.auth_token))

        def _valid_host(self) -> bool:
            raw = self.headers.get("Host", "").strip()
            if not raw:
                return False
            try:
                host = (urlsplit("//" + raw).hostname or "").casefold()
            except ValueError:
                return False
            return host in {"127.0.0.1", "localhost", "::1"}

        def _read_json(self) -> dict[str, Any]:
            content_type = self.headers.get("Content-Type", "").lower()
            if "application/json" not in content_type:
                raise ValueError("This local API accepts JSON requests only.")
            raw_length = self.headers.get("Content-Length", "")
            if not raw_length.isdigit():
                raise ValueError("Missing request length.")
            length = int(raw_length)
            if length < 0 or length > MAX_REQUEST_BODY_BYTES:
                raise ValueError("The request exceeds the 2 MB local safety limit.")
            raw = self.rfile.read(length)
            try:
                value = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError("The request body is not valid UTF-8 JSON.") from exc
            if not isinstance(value, dict):
                raise ValueError("The request body must be one JSON object.")
            return value

        def _serve_index(self) -> None:
            path = STATIC_ROOT / "index.html"
            try:
                text = path.read_text(encoding="utf-8")
            except OSError:
                return self._error(HTTPStatus.INTERNAL_SERVER_ERROR, "The packaged web interface is missing.")
            text = text.replace("__CSRF_TOKEN__", html.escape(context.csrf_token, quote=True))
            text = text.replace("__APP_VERSION__", APP_VERSION)
            return self._bytes(text.encode("utf-8"), "text/html; charset=utf-8", cache=False)

        def _serve_asset(self, relative: str) -> None:
            safe = Path(unquote(relative))
            if safe.is_absolute() or ".." in safe.parts:
                return self._error(HTTPStatus.BAD_REQUEST, "Invalid asset path.")
            target = (STATIC_ROOT / safe).resolve()
            if STATIC_ROOT.resolve() not in target.parents or not target.is_file():
                return self._error(HTTPStatus.NOT_FOUND, "Asset not found.")
            data = target.read_bytes()
            content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            if content_type.startswith("text/") or content_type in {"application/javascript", "application/json"}:
                content_type += "; charset=utf-8"
            return self._bytes(data, content_type, cache=True)

        def _json(self, payload: Any, *, status: int = HTTPStatus.OK, auth: bool = True) -> None:
            data = (json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
            return self._bytes(data, "application/json; charset=utf-8", status=status, cache=False)

        def _error(self, status: int, message: str, *, auth: bool = True) -> None:
            return self._json({"error": str(message)[:4000]}, status=status, auth=auth)

        def _bytes(
            self,
            data: bytes,
            content_type: str,
            *,
            status: int = HTTPStatus.OK,
            attachment: str = "",
            cache: bool = False,
        ) -> None:
            self.send_response(status)
            self._security_headers()
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "public, max-age=3600" if cache else "no-store")
            if attachment:
                safe = attachment.replace('"', "").replace("\r", "").replace("\n", "")
                self.send_header("Content-Disposition", f'attachment; filename="{safe}"')
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)

        def _security_headers(self) -> None:
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("Cross-Origin-Opener-Policy", "same-origin")
            self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=(), usb=(), serial=()")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
                "connect-src 'self'; font-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
            )

    return Handler


def create_server(host: str = "127.0.0.1", port: int = 0, settings: AppSettings | None = None) -> tuple[PatentBrakerHTTPServer, str]:
    context = LocalAppContext(settings)
    server = PatentBrakerHTTPServer((host, port), context)
    actual_port = int(server.server_address[1])
    url = f"http://127.0.0.1:{actual_port}/?token={context.auth_token}"
    return server, url
