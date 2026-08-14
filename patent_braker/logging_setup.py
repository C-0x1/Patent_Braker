"""Local rotating logging without recording claims or API keys."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler

from .config import log_directory


def configure_logging() -> None:
    root = logging.getLogger()
    if root.handlers:
        return
    root.setLevel(logging.INFO)
    handler = RotatingFileHandler(
        log_directory() / "patent_braker.log",
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root.addHandler(handler)
    # Keep transport libraries from writing request-level diagnostic details into the local log.
    for logger_name in ("openai", "httpx", "httpcore"):
        logging.getLogger(logger_name).setLevel(logging.WARNING)
