"""Application-wide constants."""

from __future__ import annotations

APP_NAME = "Patent Braker"
APP_SUBTITLE = "Patent Strategy & Design-Around Workbench"
APP_VERSION = "5.2.0"
ORGANIZATION_NAME = "PatentBrakerLocal"
DEFAULT_MODEL = "gpt-5.5"
MINIMUM_PYTHON = (3, 10)
MAX_CLAIM_CHARACTERS = 60_000
MAX_SOURCE_URL_CHARACTERS = 4_096
MAX_SESSION_BYTES = 32_000_000
MAX_PROPOSALS_PER_COMPONENT = 100
MAX_REQUEST_BODY_BYTES = 2_000_000

GOOGLE_PATENTS_HOSTS = {"patents.google.com", "www.google.com"}
JUSTIA_PATENTS_HOSTS = {"patents.justia.com"}
SUPPORTED_HOSTS = GOOGLE_PATENTS_HOSTS | JUSTIA_PATENTS_HOSTS

PATENT_TYPICAL_LOAD_SECONDS = (3, 25)
PATENT_HARD_TIMEOUT_SECONDS = 70

LEGAL_NOTICE = (
    "Engineering ideation only—not legal advice or a non-infringement opinion. "
    "Patent scope depends on claim construction, the specification, prosecution history, "
    "related claims, and doctrines such as equivalents. Have qualified patent counsel review "
    "any candidate before commercial use."
)
