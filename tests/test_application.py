from __future__ import annotations

import json
from pathlib import Path

from patent_braker import application


def test_open_existing_rejects_stale_runtime(tmp_path: Path, monkeypatch) -> None:
    runtime = tmp_path / "runtime.json"
    runtime.write_text(json.dumps({"url": "http://127.0.0.1:49123/?token=abc"}), encoding="utf-8")
    monkeypatch.setattr(application, "_health_ready", lambda port, timeout=2.0: False)
    monkeypatch.setattr(application, "_open_browser", lambda url: (_ for _ in ()).throw(AssertionError("must not open")))
    assert application._open_existing(runtime) is False
    assert not runtime.exists()


def test_open_existing_opens_only_verified_loopback_runtime(tmp_path: Path, monkeypatch) -> None:
    runtime = tmp_path / "runtime.json"
    runtime.write_text(json.dumps({"url": "http://127.0.0.1:49123/?token=abc"}), encoding="utf-8")
    opened = []
    monkeypatch.setattr(application, "_health_ready", lambda port, timeout=2.0: port == 49123)
    monkeypatch.setattr(application, "_open_browser", lambda url: opened.append(url) or True)
    assert application._open_existing(runtime) is True
    assert opened == ["http://127.0.0.1:49123/?token=abc"]


def test_open_existing_rejects_non_loopback_or_bad_bootstrap_url(tmp_path: Path, monkeypatch) -> None:
    runtime = tmp_path / "runtime.json"
    for bad in (
        "https://example.com/?token=abc",
        "http://localhost:1234/?token=abc",
        "http://127.0.0.1:1234/not-root?token=abc",
        "http://127.0.0.1:1234/",
    ):
        runtime.write_text(json.dumps({"url": bad}), encoding="utf-8")
        assert application._open_existing(runtime) is False
