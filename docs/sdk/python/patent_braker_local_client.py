"""Reference local client for Patent Braker 5.2.0.

This SDK is intentionally local-only. It bootstraps the private localhost URL,
keeps the HttpOnly authentication cookie in a CookieJar, extracts the CSRF token
from the packaged HTML, and exposes convenience methods for the local JSON API.
It is not a remote SaaS client and must not be used to expose Patent Braker to a
network interface.
"""
from __future__ import annotations

import http.cookiejar
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Mapping


class PatentBrakerClientError(RuntimeError):
    """A local HTTP, JSON, authentication, or job error."""


@dataclass(frozen=True)
class JobResult:
    job_id: str
    status: str
    payload: dict[str, Any]


class PatentBrakerLocalClient:
    """Standard-library client for one running Patent Braker localhost instance."""

    def __init__(self, bootstrap_url: str, *, request_timeout: float = 30.0):
        parsed = urllib.parse.urlsplit(bootstrap_url)
        if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("bootstrap_url must be an http://127.0.0.1/localhost Patent Braker URL")
        if not parsed.port:
            raise ValueError("bootstrap_url must include the local port")
        token = urllib.parse.parse_qs(parsed.query).get("token", [""])[0]
        if not token:
            raise ValueError("bootstrap_url must include the launcher token query parameter")
        self.base_url = f"http://127.0.0.1:{parsed.port}"
        self.request_timeout = float(request_timeout)
        self.cookies = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cookies))
        self.csrf_token = ""
        self._bootstrap(bootstrap_url)

    @classmethod
    def from_launch_url(cls, bootstrap_url: str, *, request_timeout: float = 30.0) -> "PatentBrakerLocalClient":
        """Create and authenticate a client from the complete one-time launcher URL."""
        return cls(bootstrap_url, request_timeout=request_timeout)

    def _bootstrap(self, bootstrap_url: str) -> None:
        try:
            with self.opener.open(bootstrap_url, timeout=self.request_timeout) as response:
                html = response.read().decode("utf-8")
        except Exception as exc:
            raise PatentBrakerClientError(f"Could not bootstrap the local session: {exc}") from exc
        match = re.search(r'<meta\s+name="csrf-token"\s+content="([^"]+)"', html)
        if not match:
            raise PatentBrakerClientError("The local page did not expose the expected CSRF metadata.")
        self.csrf_token = match.group(1)

    @staticmethod
    def _decode_json(data: bytes) -> dict[str, Any]:
        try:
            value = json.loads(data.decode("utf-8"))
        except Exception as exc:
            raise PatentBrakerClientError("The local service returned invalid JSON.") from exc
        if not isinstance(value, dict):
            raise PatentBrakerClientError("The local service returned a non-object JSON payload.")
        return value

    def request(self, method: str, path: str, body: Mapping[str, Any] | None = None, *, timeout: float | None = None) -> dict[str, Any]:
        if not path.startswith("/"):
            raise ValueError("path must start with /")
        headers = {"Accept": "application/json"}
        data = None
        if method.upper() not in {"GET", "HEAD"}:
            headers["Content-Type"] = "application/json"
            headers["X-Patent-Braker-CSRF"] = self.csrf_token
            data = json.dumps(dict(body or {}), ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(self.base_url + path, data=data, headers=headers, method=method.upper())
        try:
            with self.opener.open(request, timeout=timeout or self.request_timeout) as response:
                return self._decode_json(response.read())
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            try:
                payload = self._decode_json(raw)
                message = payload.get("error", f"HTTP {exc.code}")
            except PatentBrakerClientError:
                message = f"HTTP {exc.code}"
            raise PatentBrakerClientError(str(message)) from exc
        except Exception as exc:
            raise PatentBrakerClientError(f"Local request failed: {exc}") from exc

    def download(self, path: str, *, timeout: float | None = None) -> bytes:
        request = urllib.request.Request(self.base_url + path, headers={"Accept": "*/*"})
        try:
            with self.opener.open(request, timeout=timeout or self.request_timeout) as response:
                return response.read()
        except Exception as exc:
            raise PatentBrakerClientError(f"Download failed: {exc}") from exc

    # Application/status/settings -------------------------------------------------
    def status(self) -> dict[str, Any]: return self.request("GET", "/api/status")
    def settings(self) -> dict[str, Any]: return self.request("GET", "/api/settings")
    def update_settings(self, **values: Any) -> dict[str, Any]: return self.request("POST", "/api/settings", values)
    def recent_sessions(self) -> dict[str, Any]: return self.request("GET", "/api/recent-sessions")
    def clear_recent_sessions(self) -> dict[str, Any]: return self.request("POST", "/api/recent-sessions/clear", {})
    def test_connection(self) -> str: return str(self.request("POST", "/api/connection-test", {})["job_id"])
    def shutdown(self) -> dict[str, Any]: return self.request("POST", "/api/shutdown", {})

    # Case creation/loading -------------------------------------------------------
    def create_demo(self) -> str: return str(self.request("POST", "/api/cases/demo", {})["case_id"])
    def create_manual(self, claim_text: str, source_url: str = "") -> str:
        return str(self.request("POST", "/api/cases/manual", {"claim_text": claim_text, "source_url": source_url})["case_id"])
    def load_recent(self, filename: str) -> str:
        return str(self.request("POST", "/api/cases/recent", {"filename": filename})["case_id"])
    def start_patent_load(self, url: str) -> str:
        return str(self.request("POST", "/api/patents/load", {"url": url})["job_id"])
    def start_strategic(self, patent_urls: list[str], **engagement: Any) -> str:
        body = {"patent_urls": patent_urls, **engagement}
        return str(self.request("POST", "/api/strategic/start", body)["job_id"])

    # Job lifecycle ---------------------------------------------------------------
    def job(self, job_id: str) -> dict[str, Any]:
        return self.request("GET", f"/api/jobs/{urllib.parse.quote(job_id, safe='')}")
    def cancel_job(self, job_id: str) -> dict[str, Any]:
        return self.request("POST", f"/api/jobs/{urllib.parse.quote(job_id, safe='')}/cancel", {})
    def wait_job(self, job_id: str, *, timeout: float = 900.0, poll_interval: float = 0.5) -> JobResult:
        deadline = time.monotonic() + timeout
        while True:
            payload = self.job(job_id)
            status = str(payload.get("status", ""))
            if status == "complete": return JobResult(job_id, status, payload)
            if status in {"failed", "canceled", "timed_out"}:
                raise PatentBrakerClientError(str(payload.get("error") or f"Job ended as {status}."))
            if time.monotonic() >= deadline:
                raise PatentBrakerClientError(f"Timed out waiting for local job {job_id}.")
            time.sleep(max(0.1, poll_interval))

    # Case/workbench --------------------------------------------------------------
    def case(self, case_id: str) -> dict[str, Any]:
        return self.request("GET", f"/api/cases/{urllib.parse.quote(case_id, safe='')}")
    def select_claim(self, case_id: str, claim_number: int) -> dict[str, Any]:
        return self.request("POST", f"/api/cases/{urllib.parse.quote(case_id, safe='')}/select-claim", {"claim_number": claim_number})
    def analyze(self, case_id: str) -> str:
        return str(self.request("POST", f"/api/cases/{urllib.parse.quote(case_id, safe='')}/analyze", {})["job_id"])
    def create_workstream(self, case_id: str, *, name: str, component_ids: list[int], objective: str = "", constraints: str = "") -> dict[str, Any]:
        return self.request("POST", f"/api/cases/{urllib.parse.quote(case_id, safe='')}/workstreams", {
            "name": name, "component_ids": component_ids, "objective": objective, "constraints": constraints,
        })["workstream"]
    def update_workstream(self, case_id: str, workstream_id: str, **changes: Any) -> dict[str, Any]:
        return self.request("POST", f"/api/cases/{urllib.parse.quote(case_id, safe='')}/workstreams/{urllib.parse.quote(workstream_id, safe='')}/update", changes)["workstream"]
    def generate_candidate(self, case_id: str, workstream_id: str) -> dict[str, Any]:
        return self.request("POST", f"/api/cases/{urllib.parse.quote(case_id, safe='')}/workstreams/{urllib.parse.quote(workstream_id, safe='')}/generate", {})
    def review_candidate(self, case_id: str, candidate_id: str, *, status: str | None = None, notes: str | None = None) -> dict[str, Any]:
        body = {}; 
        if status is not None: body["status"] = status
        if notes is not None: body["notes"] = notes
        return self.request("POST", f"/api/cases/{urllib.parse.quote(case_id, safe='')}/candidates/{urllib.parse.quote(candidate_id, safe='')}/review", body)["candidate"]
    def explain_candidate(self, case_id: str, candidate_id: str, subject: str = "combined") -> dict[str, Any]:
        return self.request("POST", f"/api/cases/{urllib.parse.quote(case_id, safe='')}/candidates/{urllib.parse.quote(candidate_id, safe='')}/explain", {"subject": subject})

    # Assembly --------------------------------------------------------------------
    def create_assembly(self, case_id: str, *, name: str, candidate_ids: list[str]) -> dict[str, Any]:
        return self.request("POST", f"/api/cases/{urllib.parse.quote(case_id, safe='')}/assemblies", {"name": name, "candidate_ids": candidate_ids})["assembly"]
    def resolve_assembly(self, case_id: str, assembly_id: str, *, conflict_id: str, resolution: str, candidate_id: str = "", custom_text: str = "") -> dict[str, Any]:
        return self.request("POST", f"/api/cases/{urllib.parse.quote(case_id, safe='')}/assemblies/{urllib.parse.quote(assembly_id, safe='')}/resolve", {
            "conflict_id": conflict_id, "resolution": resolution, "candidate_id": candidate_id, "custom_text": custom_text,
        })["assembly"]
    def accept_assembly(self, case_id: str, assembly_id: str) -> dict[str, Any]:
        return self.request("POST", f"/api/cases/{urllib.parse.quote(case_id, safe='')}/assemblies/{urllib.parse.quote(assembly_id, safe='')}/accept", {})["assembly"]

    # Strategic/prior art/filing --------------------------------------------------
    def create_strategy_workstream(self, case_id: str, report_id: str, recommendation_index: int, component_ids: list[int]) -> dict[str, Any]:
        return self.request("POST", f"/api/cases/{urllib.parse.quote(case_id, safe='')}/strategic/{urllib.parse.quote(report_id, safe='')}/workstream", {
            "recommendation_index": recommendation_index, "component_ids": component_ids,
        })["workstream"]
    def discover_prior_art(self, case_id: str, **request: Any) -> str:
        return str(self.request("POST", f"/api/cases/{urllib.parse.quote(case_id, safe='')}/prior-art/discover", request)["job_id"])
    def add_manual_reference(self, case_id: str, report_id: str, reference: Mapping[str, Any]) -> dict[str, Any]:
        return self.request("POST", f"/api/cases/{urllib.parse.quote(case_id, safe='')}/prior-art/{urllib.parse.quote(report_id, safe='')}/references", {"reference": dict(reference)})["prior_art_report"]
    def build_filing_package(self, case_id: str, **request: Any) -> str:
        return str(self.request("POST", f"/api/cases/{urllib.parse.quote(case_id, safe='')}/filing/build", request)["job_id"])
    def revise_filing_package(self, case_id: str, package_id: str, **request: Any) -> str:
        return str(self.request("POST", f"/api/cases/{urllib.parse.quote(case_id, safe='')}/filing/{urllib.parse.quote(package_id, safe='')}/revise", request)["job_id"])

    # Exports ---------------------------------------------------------------------
    def export_json(self, case_id: str) -> bytes:
        return self.download(f"/api/cases/{urllib.parse.quote(case_id, safe='')}/export.json")
    def export_markdown(self, case_id: str) -> bytes:
        return self.download(f"/api/cases/{urllib.parse.quote(case_id, safe='')}/export.md")
