"""Configuration, paths, API-key loading, and private local persistence."""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .constants import DEFAULT_MODEL
from .secure_io import atomic_write_text, ensure_private_directory


class ConfigurationError(RuntimeError):
    """Raised when required local configuration is missing or invalid."""


def project_root() -> Path:
    configured = (
        os.getenv("PATENT_BRAKER_ROOT", "").strip()
        or os.getenv("PATENT_BREAKER_ROOT", "").strip()
    )
    if configured:
        return Path(configured).expanduser().resolve()
    return Path(__file__).resolve().parent.parent


def key_file_path() -> Path:
    return project_root() / "OpenAI_API_Key"


def _xdg_base(variable: str, fallback: Path) -> Path:
    configured = os.getenv(variable, "").strip()
    return Path(configured).expanduser() if configured else fallback


def settings_directory() -> Path:
    base = _xdg_base("XDG_CONFIG_HOME", Path.home() / ".config")
    return ensure_private_directory(base / "Patent_Braker")


def data_directory() -> Path:
    base = _xdg_base("XDG_DATA_HOME", Path.home() / ".local" / "share")
    return ensure_private_directory(base / "Patent_Braker")


def log_directory() -> Path:
    return ensure_private_directory(data_directory() / "logs")


def sessions_directory() -> Path:
    return ensure_private_directory(data_directory() / "sessions")


@dataclass(slots=True)
class AppSettings:
    model: str = DEFAULT_MODEL
    timeout_seconds: int = 180
    max_output_tokens: int = 16000
    patent_timeout_seconds: int = 60
    autosave_sessions: bool = True

    @classmethod
    def from_mapping(cls, payload: dict[str, Any]) -> "AppSettings":
        settings = cls()
        if isinstance(payload.get("model"), str) and _valid_model_name(payload["model"]):
            settings.model = payload["model"].strip()
        if isinstance(payload.get("timeout_seconds"), int):
            settings.timeout_seconds = min(600, max(30, payload["timeout_seconds"]))
        if isinstance(payload.get("max_output_tokens"), int):
            settings.max_output_tokens = min(32_000, max(1_000, payload["max_output_tokens"]))
        if isinstance(payload.get("patent_timeout_seconds"), int):
            settings.patent_timeout_seconds = min(180, max(20, payload["patent_timeout_seconds"]))
        if isinstance(payload.get("autosave_sessions"), bool):
            settings.autosave_sessions = payload["autosave_sessions"]
        return settings


MODEL_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


def _valid_model_name(value: str) -> bool:
    candidate = value.strip()
    return bool(candidate and MODEL_NAME_RE.fullmatch(candidate) and not candidate.startswith("sk-"))


def validate_model_name(value: str) -> str:
    candidate = value.strip()
    if not _valid_model_name(candidate):
        raise ConfigurationError(
            "Enter only an OpenAI model name, such as gpt-5.5. Do not paste an API key, claim text, or spaces into the model field."
        )
    return candidate


SETTINGS_PATH = settings_directory() / "settings.json"


def load_settings() -> AppSettings:
    if not SETTINGS_PATH.exists():
        return AppSettings()
    try:
        if SETTINGS_PATH.stat().st_size > 128_000:
            return AppSettings()
        payload = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return AppSettings()
    if not isinstance(payload, dict):
        return AppSettings()
    return AppSettings.from_mapping(payload)


def save_settings(settings: AppSettings) -> None:
    settings.model = validate_model_name(settings.model)
    payload = json.dumps(asdict(settings), indent=2, sort_keys=True)
    atomic_write_text(SETTINGS_PATH, payload + "\n")


def load_api_key(path: Path | None = None) -> str:
    target = path or key_file_path()
    if not target.exists():
        raise ConfigurationError(
            f"The API key file does not exist: {target}\n"
            "Create it and paste exactly one OpenAI API key with no label or quotes."
        )
    try:
        if target.stat().st_size > 2_048:
            raise ConfigurationError("OpenAI_API_Key is unexpectedly large. It must contain only one API key.")
        raw = target.read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigurationError(f"The API key file could not be read: {exc}") from exc

    key = raw.strip()
    if not key:
        raise ConfigurationError(
            f"The API key file is empty: {target}\n"
            "Paste exactly the OpenAI API key into that file, then restart or test again."
        )
    if any(character.isspace() for character in key) or "=" in key:
        raise ConfigurationError(
            "OpenAI_API_Key must contain exactly one API key and no spaces, labels, equals sign, or extra lines."
        )
    if not key.startswith("sk-"):
        raise ConfigurationError(
            "The value in OpenAI_API_Key does not look like an OpenAI API key. Paste the complete value beginning with sk-."
        )
    if len(key) < 20:
        raise ConfigurationError("The value in OpenAI_API_Key is too short to be a valid API key.")
    try:
        target.chmod(0o600)
    except OSError:
        pass
    return key


def api_key_status() -> tuple[bool, str]:
    try:
        key = load_api_key()
    except ConfigurationError as exc:
        return False, str(exc)
    return True, "API key found in the owner-private OpenAI_API_Key file."
