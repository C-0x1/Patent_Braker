"""Text normalization, URL validation, and claim-component span alignment."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TypeVar
from urllib.parse import urlparse, urlunparse

from .constants import GOOGLE_PATENTS_HOSTS, JUSTIA_PATENTS_HOSTS, MAX_CLAIM_CHARACTERS, MAX_SOURCE_URL_CHARACTERS


ComponentT = TypeVar("ComponentT")


@dataclass(frozen=True, slots=True)
class ComponentSpan:
    component_id: int
    start: int
    end: int


def clean_claim_text(text: str) -> str:
    text = text.replace("\u00a0", " ").replace("\u200b", "")
    return re.sub(r"\s+", " ", text).strip()


def validate_claim_text(text: str) -> str:
    """Normalize and validate one complete claim before an API request."""

    cleaned = clean_claim_text(text)
    if len(cleaned) < 35:
        raise ValueError("Paste or select one complete patent claim before continuing.")
    if len(cleaned) > MAX_CLAIM_CHARACTERS:
        raise ValueError(
            f"The selected text is {len(cleaned):,} characters, which is too large to be one claim. "
            "Select only the complete numbered claim, not the full patent document."
        )
    return cleaned


def _collapsed_with_mapping(text: str) -> tuple[str, list[int]]:
    collapsed: list[str] = []
    mapping: list[int] = []
    pending_space = False
    for index, character in enumerate(text):
        if character.isspace():
            pending_space = bool(collapsed)
            continue
        if pending_space:
            collapsed.append(" ")
            mapping.append(max(0, index - 1))
            pending_space = False
        collapsed.append(character)
        mapping.append(index)
    return "".join(collapsed), mapping


def find_component_spans(claim_text: str, components: list[object]) -> tuple[list[ComponentSpan], list[int]]:
    """Find non-overlapping component text in the original claim, tolerating whitespace changes."""

    normalized_claim, mapping = _collapsed_with_mapping(claim_text)
    normalized_claim_lower = normalized_claim.casefold()
    spans: list[ComponentSpan] = []
    unmatched: list[int] = []
    search_cursor = 0
    occupied: list[tuple[int, int]] = []

    for component in components:
        component_id = int(getattr(component, "id"))
        exact_text = str(getattr(component, "exact_text"))
        normalized_part, _ = _collapsed_with_mapping(exact_text.strip())
        if not normalized_part:
            unmatched.append(component_id)
            continue

        position = normalized_claim.find(normalized_part, search_cursor)
        if position < 0:
            position = normalized_claim_lower.find(normalized_part.casefold(), search_cursor)
        if position < 0:
            position = normalized_claim.find(normalized_part)
        if position < 0:
            position = normalized_claim_lower.find(normalized_part.casefold())
        if position < 0:
            unmatched.append(component_id)
            continue

        normalized_end = position + len(normalized_part)
        if position >= len(mapping) or normalized_end - 1 >= len(mapping):
            unmatched.append(component_id)
            continue
        original_start = mapping[position]
        original_end = mapping[normalized_end - 1] + 1

        overlap = any(original_start < existing_end and original_end > existing_start for existing_start, existing_end in occupied)
        if overlap:
            alternate_start = normalized_end
            alternate = normalized_claim.find(normalized_part, alternate_start)
            if alternate < 0:
                alternate = normalized_claim_lower.find(normalized_part.casefold(), alternate_start)
            if alternate >= 0:
                original_start = mapping[alternate]
                original_end = mapping[alternate + len(normalized_part) - 1] + 1
                position = alternate
                normalized_end = alternate + len(normalized_part)
                overlap = any(
                    original_start < existing_end and original_end > existing_start
                    for existing_start, existing_end in occupied
                )
        if overlap:
            unmatched.append(component_id)
            continue

        spans.append(ComponentSpan(component_id, original_start, original_end))
        occupied.append((original_start, original_end))
        search_cursor = normalized_end

    spans.sort(key=lambda item: (item.start, item.end))
    return spans, unmatched


def order_components_by_claim(claim_text: str, components: list[ComponentT]) -> list[ComponentT]:
    """Return components in textual claim order and rewrite their IDs sequentially.

    Structured model output normally follows the requested order, but this local normalization
    guarantees that yellow badges always count from left to right even when the model drifts.
    Unmatched components remain at the end in their original relative order.
    """

    ranked: list[tuple[int, int, ComponentT]] = []
    unmatched_base = len(claim_text) + 1
    for original_index, component in enumerate(components):
        spans, _ = find_component_spans(claim_text, [component])
        start = spans[0].start if spans else unmatched_base + original_index
        ranked.append((start, original_index, component))

    ordered = [component for _start, _original_index, component in sorted(ranked)]
    for sequential_id, component in enumerate(ordered, start=1):
        setattr(component, "id", sequential_id)
    return ordered


def normalize_patent_url(value: str) -> str:
    candidate = value.strip()
    if len(candidate) > MAX_SOURCE_URL_CHARACTERS:
        raise ValueError("The patent URL is unexpectedly long. Paste a normal Google Patents or Justia patent URL.")
    if not candidate:
        raise ValueError("Paste a Google Patents or Justia patent URL.")
    if "://" not in candidate:
        candidate = "https://" + candidate
    parsed = urlparse(candidate)
    host = (parsed.hostname or "").lower()
    path = parsed.path or "/"

    if parsed.username is not None or parsed.password is not None:
        raise ValueError("Patent URLs containing embedded usernames or passwords are not accepted.")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError("The patent URL contains an invalid network port.") from exc
    if port is not None and port not in {80, 443}:
        raise ValueError("Only standard HTTP/HTTPS ports are accepted for patent pages.")

    is_google = host in GOOGLE_PATENTS_HOSTS and (
        host == "patents.google.com" or path.lower().startswith("/patent") or "/patents/" in path.lower()
    )
    is_justia = host in JUSTIA_PATENTS_HOSTS and "/patent" in path.lower()
    if not (is_google or is_justia):
        raise ValueError(
            "Only Google Patents and Justia patent pages are accepted. "
            "Examples: https://patents.google.com/patent/US... or https://patents.justia.com/patent/..."
        )
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("The patent URL must use http or https.")

    # Patent browsing is always upgraded to HTTPS and fragments are removed. Rebuild the
    # netloc from the validated hostname so odd casing/default ports cannot leak through.
    netloc = host
    if port == 443:
        netloc = f"{host}:443"
    return urlunparse(("https", netloc, path, parsed.params, parsed.query, ""))


def claim_number_hint(text: str) -> str:
    match = re.match(r"^\s*(?:claim\s+)?(\d+)\s*[\.:\)]", text, flags=re.IGNORECASE)
    return match.group(1) if match else ""


ANALYSIS_WORD_RE = re.compile(r"\S+")


def claim_word_count(text: str) -> int:
    """Count whitespace-delimited claim words for request planning."""

    return len(ANALYSIS_WORD_RE.findall(clean_claim_text(text)))


def split_claim_for_atomic_analysis(
    text: str,
    *,
    target_words: int = 90,
    max_words: int = 125,
    min_words: int = 30,
) -> list[str]:
    """Split one normalized claim into bounded, contiguous analysis segments.

    Patent claims are normally punctuated with semicolons and clause-introducing
    words such as ``wherein``. The splitter prefers those boundaries, then commas,
    and only falls back to a whitespace boundary when a claim contains an unusually
    long unpunctuated clause. No text is dropped or rewritten.
    """

    cleaned = clean_claim_text(text)
    if not cleaned:
        return []
    target_words = max(4, int(target_words))
    max_words = max(target_words, int(max_words))
    min_words = max(1, min(int(min_words), target_words))
    words = list(ANALYSIS_WORD_RE.finditer(cleaned))
    if len(words) <= max_words:
        return [cleaned]

    segments: list[str] = []
    start_index = 0
    total = len(words)
    clause_starters = {
        "wherein",
        "whereby",
        "whereas",
        "such",
        "and",
        "or",
        "the",
        "said",
        "a",
        "an",
    }

    while start_index < total:
        remaining = total - start_index
        if remaining <= max_words:
            start_char = words[start_index].start()
            segments.append(cleaned[start_char:].strip())
            break

        earliest = min(total - 1, start_index + min_words)
        latest = min(total - 1, start_index + max_words)
        target = min(total - 1, start_index + target_words)
        candidates: list[tuple[int, int, int]] = []
        # Candidate tuple: higher punctuation score first, then proximity to target.
        for boundary_index in range(earliest, latest + 1):
            token = words[boundary_index - 1].group(0) if boundary_index > start_index else ""
            next_token = words[boundary_index].group(0).casefold().strip("()[]{}.,;:")
            score = 0
            if token.endswith(";"):
                score = 100
            elif token.endswith("."):
                score = 96
            elif token.endswith(":"):
                score = 92
            elif next_token in {"wherein", "whereby", "whereas"}:
                score = 90
            elif token.endswith(",") and next_token in clause_starters:
                score = 82
            elif token.endswith(","):
                score = 66
            if score:
                candidates.append((score, -abs(boundary_index - target), boundary_index))

        boundary = max(candidates)[2] if candidates else min(total, start_index + max_words)
        if boundary <= start_index:
            boundary = min(total, start_index + max_words)
        start_char = words[start_index].start()
        end_char = words[boundary - 1].end()
        segment = cleaned[start_char:end_char].strip()
        if segment:
            segments.append(segment)
        start_index = boundary

    return segments or [cleaned]
