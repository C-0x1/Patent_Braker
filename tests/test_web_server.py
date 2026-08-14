from __future__ import annotations

import http.client
import json
import threading
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.parse import urlparse

import pytest

from patent_braker.config import AppSettings
from patent_braker.web_server import create_server


class LocalClient:
    def __init__(self, bootstrap_url: str, csrf: str):
        self.base = f"http://127.0.0.1:{urlparse(bootstrap_url).port}"
        jar = CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        self.csrf = csrf
        response = self.opener.open(bootstrap_url, timeout=5)
        assert response.status == 200
        self.index = response.read().decode()

    def get(self, path: str):
        try:
            r = self.opener.open(self.base + path, timeout=5)
            return r.status, dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read()

    def post(self, path: str, payload: dict, *, csrf: str | None = None, content_type: str = "application/json"):
        req = urllib.request.Request(
            self.base + path,
            data=json.dumps(payload).encode(),
            method="POST",
            headers={"Content-Type": content_type, "X-Patent-Braker-CSRF": self.csrf if csrf is None else csrf},
        )
        try:
            r = self.opener.open(req, timeout=5)
            return r.status, dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read()


def server_client():
    server, url = create_server(settings=AppSettings(autosave_sessions=False))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    client = LocalClient(url, server.context.csrf_token)
    return server, thread, client


def stop(server, thread):
    server.shutdown(); server.server_close(); server.context.jobs.shutdown(); thread.join(timeout=2)


def test_bootstrap_redirect_is_not_cacheable() -> None:
    server, url = create_server(settings=AppSettings(autosave_sessions=False))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        parsed = urlparse(url)
        conn = http.client.HTTPConnection("127.0.0.1", parsed.port, timeout=5)
        conn.request("GET", parsed.path + "?" + parsed.query)
        response = conn.getresponse()
        response.read()
        conn.close()
        assert response.status == 303
        assert response.headers["Cache-Control"] == "no-store"
        assert response.headers["Pragma"] == "no-cache"
        assert "HttpOnly" in response.headers["Set-Cookie"]
        assert "SameSite=Strict" in response.headers["Set-Cookie"]
    finally:
        stop(server, thread)


def test_health_auth_bootstrap_and_security_headers() -> None:
    server, thread, client = server_client()
    try:
        assert "<div id=\"app\"" in client.index
        status, headers, body = client.get("/api/status")
        assert status == 200
        payload = json.loads(body)
        assert payload["graphics_dependency"] == "none"
        assert payload["native_reader"] is True
        assert headers["X-Frame-Options"] == "DENY"
        assert "default-src 'self'" in headers["Content-Security-Policy"]
        assert headers["Cache-Control"] == "no-store"
    finally:
        stop(server, thread)


def test_favicon_is_empty_success_without_console_noise() -> None:
    server, thread, client = server_client()
    try:
        status, headers, body = client.get("/favicon.ico")
        assert status == 204
        assert body == b""
        assert headers["Content-Type"].startswith("image/x-icon")
    finally:
        stop(server, thread)


def test_unauthenticated_and_invalid_host_are_rejected() -> None:
    server, thread, client = server_client()
    try:
        port = server.server_address[1]
        with pytest.raises(urllib.error.HTTPError) as exc:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status", timeout=5)
        assert exc.value.code == 401
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        conn.request("GET", "/health", headers={"Host": "evil.example"})
        response = conn.getresponse(); response.read(); conn.close()
        assert response.status == 400
    finally:
        stop(server, thread)


def test_csrf_and_json_contract() -> None:
    server, thread, client = server_client()
    try:
        status, _, body = client.post("/api/cases/demo", {}, csrf="wrong")
        assert status == 403
        assert "CSRF" in json.loads(body)["error"]
        status, _, body = client.post("/api/cases/demo", {}, content_type="text/plain")
        assert status == 400
        assert "JSON" in json.loads(body)["error"]
    finally:
        stop(server, thread)


def test_offline_demo_case_and_exports() -> None:
    server, thread, client = server_client()
    try:
        status, _, body = client.post("/api/cases/demo", {})
        assert status == 201
        case_id = json.loads(body)["case_id"]
        status, _, body = client.get(f"/api/cases/{case_id}")
        case = json.loads(body)
        assert case["analysis"]["components"]
        assert len(case["patent"]["claims"]) == 3
        status, headers, body = client.get(f"/api/cases/{case_id}/export.json")
        assert status == 200 and b"engineering record" in body
        assert "attachment" in headers["Content-Disposition"]
        status, headers, body = client.get(f"/api/cases/{case_id}/export.md")
        assert status == 200 and b"Original claim" in body
        assert headers["Content-Type"].startswith("text/markdown")
    finally:
        stop(server, thread)


def test_manual_case_validation() -> None:
    server, thread, client = server_client()
    try:
        status, _, body = client.post("/api/cases/manual", {"claim_text": "too short"})
        assert status == 400
        claim = "1. A complete patent claim comprising a processor and a memory configured to store instructions."
        status, _, body = client.post("/api/cases/manual", {"claim_text": claim})
        assert status == 201
        case_id = json.loads(body)["case_id"]
        status, _, body = client.get(f"/api/cases/{case_id}")
        assert json.loads(body)["claim_text"] == claim
    finally:
        stop(server, thread)


def test_asset_path_traversal_and_missing_case() -> None:
    server, thread, client = server_client()
    try:
        status, _, _ = client.get("/assets/../config.py")
        assert status in {400, 404}
        status, _, body = client.get("/api/cases/not-found")
        assert status == 404
        assert "no longer available" in json.loads(body)["error"]
    finally:
        stop(server, thread)


def test_settings_strict_bounds_without_writing_real_profile(monkeypatch: pytest.MonkeyPatch) -> None:
    saved = []
    monkeypatch.setattr("patent_braker.web_server.save_settings", lambda settings: saved.append(settings))
    server, thread, client = server_client()
    try:
        status, _, body = client.post("/api/settings", {
            "model": "gpt-5.5",
            "timeout_seconds": 9999,
            "max_output_tokens": 2,
            "patent_timeout_seconds": 1,
            "autosave_sessions": False,
        })
        assert status == 200
        data = json.loads(body)["settings"]
        assert data["timeout_seconds"] == 600
        assert data["max_output_tokens"] == 1000
        assert data["patent_timeout_seconds"] == 20
        assert data["autosave_sessions"] is False
        assert saved
    finally:
        stop(server, thread)


def test_settings_reject_type_confusion(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("patent_braker.web_server.save_settings", lambda settings: None)
    server, thread, client = server_client()
    try:
        status, _, body = client.post("/api/settings", {"autosave_sessions": "false"})
        assert status == 400
        assert "true or false" in json.loads(body)["error"]

        status, _, body = client.post("/api/settings", {"timeout_seconds": True})
        assert status == 400
        assert "whole number" in json.loads(body)["error"]

        status, _, body = client.post("/api/settings", {"model": ["gpt-5.5"]})
        assert status == 400
        assert "text value" in json.loads(body)["error"]
    finally:
        stop(server, thread)


def test_clear_recent_sessions_api_is_csrf_protected_and_preserves_other_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sessions = tmp_path / "sessions"
    sessions.mkdir(mode=0o700)
    monkeypatch.setattr("patent_braker.state.sessions_directory", lambda: sessions)
    (sessions / "one.json").write_text("{}", encoding="utf-8")
    (sessions / "two.json").write_text("{}", encoding="utf-8")
    (sessions / "keep.txt").write_text("keep", encoding="utf-8")
    server, thread, client = server_client()
    try:
        status, _, body = client.post("/api/recent-sessions/clear", {}, csrf="wrong")
        assert status == 403
        assert len(list(sessions.glob("*.json"))) == 2

        status, _, body = client.post("/api/recent-sessions/clear", {})
        assert status == 200
        payload = json.loads(body)
        assert payload["ok"] is True
        assert payload["removed_count"] == 2
        assert list(sessions.glob("*.json")) == []
        assert (sessions / "keep.txt").read_text(encoding="utf-8") == "keep"
    finally:
        stop(server, thread)
