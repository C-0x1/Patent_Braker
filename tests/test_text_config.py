from __future__ import annotations

import json
import stat
from pathlib import Path

import pytest

from patent_braker import config
from patent_braker.config import AppSettings, ConfigurationError
from patent_braker.schemas import ClaimComponent
from patent_braker.text_utils import (
    claim_number_hint,
    clean_claim_text,
    find_component_spans,
    normalize_patent_url,
    order_components_by_claim,
    validate_claim_text,
)
from tests.helpers import component


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (" 1.  A\n system\u00a0 comprising ", "1. A system comprising"),
        ("a\u200b b\t c", "a b c"),
    ],
)
def test_clean_claim_text(raw: str, expected: str) -> None:
    assert clean_claim_text(raw) == expected


def test_validate_claim_bounds() -> None:
    with pytest.raises(ValueError, match="complete patent claim"):
        validate_claim_text("1. too short")
    assert validate_claim_text("1. A complete system claim comprising a processor and a memory storing instructions.").startswith("1.")


@pytest.mark.parametrize(
    ("url", "prefix"),
    [
        ("patents.google.com/patent/US123", "https://patents.google.com/patent/US123"),
        ("http://patents.justia.com/patent/example#claims", "https://patents.justia.com/patent/example"),
        ("https://www.google.com/patents/US123?x=1", "https://www.google.com/patents/US123?x=1"),
    ],
)
def test_supported_urls_normalized(url: str, prefix: str) -> None:
    assert normalize_patent_url(url) == prefix


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com/patent/US123",
        "file:///etc/passwd",
        "https://user:pass@patents.google.com/patent/US123",
        "https://patents.google.com:8080/patent/US123",
        "https://www.google.com/search?q=patent",
        "",
    ],
)
def test_unsupported_urls_rejected(url: str) -> None:
    with pytest.raises(ValueError):
        normalize_patent_url(url)


def test_component_alignment_is_ordered_and_whitespace_tolerant() -> None:
    claim = "1. A system comprising an optical\n emitter, a controller, and an optical emitter coupled to the controller."
    parts = [component(9, "an optical emitter"), component(2, "a controller"), component(3, "an optical emitter")]
    spans, unmatched = find_component_spans(claim, parts)
    assert unmatched == []
    assert [claim[s.start:s.end].replace("\n", " ") for s in spans] == ["an optical  emitter", "a controller", "an optical emitter"]
    ordered = order_components_by_claim(claim, [parts[1], parts[0], parts[2]])
    assert [p.id for p in ordered] == [1, 2, 3]
    assert ordered[0].exact_text == "an optical emitter"


def test_unmatched_component_reported() -> None:
    spans, unmatched = find_component_spans("1. A long enough claim comprising a processor and a memory.", [component(4, "a turbine")])
    assert spans == []
    assert unmatched == [4]


@pytest.mark.parametrize(("text", "number"), [("1. A device", "1"), ("Claim 22: A method", "22"), ("A device", "")])
def test_claim_number_hint(text: str, number: str) -> None:
    assert claim_number_hint(text) == number


def test_default_and_upper_structured_token_budget() -> None:
    assert AppSettings().max_output_tokens == 16_000
    assert AppSettings.from_mapping({"max_output_tokens": 99_999}).max_output_tokens == 32_000


def test_settings_clamped_and_model_validated() -> None:
    settings = AppSettings.from_mapping({"model": "gpt-5.5", "timeout_seconds": 9999, "max_output_tokens": 5, "patent_timeout_seconds": 1, "autosave_sessions": False})
    assert settings.timeout_seconds == 600
    assert settings.max_output_tokens == 1000
    assert settings.patent_timeout_seconds == 20
    assert settings.autosave_sessions is False
    with pytest.raises(ConfigurationError):
        config.validate_model_name("sk-secret")
    with pytest.raises(ConfigurationError):
        config.validate_model_name("claim text here")


def test_api_key_validation_and_permissions(tmp_path: Path) -> None:
    key_path = tmp_path / "OpenAI_API_Key"
    key_path.write_text("sk-" + "x" * 40 + "\n", encoding="utf-8")
    key_path.chmod(0o644)
    key = config.load_api_key(key_path)
    assert key.startswith("sk-") and len(key) > 20
    assert stat.S_IMODE(key_path.stat().st_mode) == 0o600
    for invalid in ["", "OPENAI_API_KEY=sk-test", "sk-test with space", "not-a-key", "sk-short"]:
        key_path.write_text(invalid, encoding="utf-8")
        with pytest.raises(ConfigurationError):
            config.load_api_key(key_path)


def test_settings_round_trip_private(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "settings.json"
    monkeypatch.setattr(config, "SETTINGS_PATH", target)
    settings = AppSettings(model="gpt-5.5", timeout_seconds=99, max_output_tokens=3456, patent_timeout_seconds=44, autosave_sessions=False)
    config.save_settings(settings)
    loaded = config.load_settings()
    assert loaded == settings
    assert stat.S_IMODE(target.stat().st_mode) == 0o600
    payload = json.loads(target.read_text())
    assert "api" not in " ".join(payload).lower()
