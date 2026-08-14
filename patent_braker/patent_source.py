"""Secure patent-page retrieval and complete numbered-claim reconstruction.

The application deliberately renders patent content in its own responsive reader rather
than embedding Chromium. This keeps the workflow independent of GPU, Wayland, VMware,
and Qt WebEngine behavior while preserving complete-claim selection.
"""

from __future__ import annotations

import re
import threading
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Callable, Iterable
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup, Tag

from .constants import MAX_CLAIM_CHARACTERS, SUPPORTED_HOSTS
from .text_utils import clean_claim_text, normalize_patent_url

ProgressCallback = Callable[[int, str, str], None]

MAX_PATENT_HTML_BYTES = 16_000_000
MAX_PATENT_CLAIMS = 500
BLOCK_SEPARATOR = "\n"
CLAIM_START_RE = re.compile(r"^\s*(\d{1,4})\s*[\.\):]\s*(.+)", re.DOTALL)
DEPENDENCY_RE = re.compile(
    r"\b(?:claim|claims)\s+((?:\d{1,4})(?:\s*(?:,|and|or|through|to|-)\s*\d{1,4})*)",
    re.IGNORECASE,
)
NUMBER_RE = re.compile(r"\d{1,4}")
SECTION_HEADINGS = {
    "claims",
    "what is claimed is",
    "what is claimed",
    "claim",
}
STOP_HEADINGS = {
    "description",
    "detailed description",
    "patent citations",
    "cited by",
    "similar documents",
    "legal events",
    "classifications",
    "family to family citations",
    "priority applications",
    "applications claiming priority",
    "non-patent citations",
    "references cited",
    "referenced cited",
    "patent history",
    "current u.s. class",
}


class PatentSourceError(RuntimeError):
    """User-facing patent retrieval or parsing failure."""


@dataclass(frozen=True, slots=True)
class PatentClaim:
    number: int
    text: str
    dependent_on: tuple[int, ...] = ()

    @property
    def is_independent(self) -> bool:
        return not self.dependent_on

    def to_dict(self) -> dict[str, object]:
        return {
            "number": self.number,
            "text": self.text,
            "dependent_on": list(self.dependent_on),
            "is_independent": self.is_independent,
        }


@dataclass(frozen=True, slots=True)
class PatentDocument:
    source_url: str
    title: str
    publication_number: str
    abstract: str
    claims: tuple[PatentClaim, ...]
    inventors: tuple[str, ...] = ()
    assignee: str = ""
    filing_date: str = ""
    publication_date: str = ""
    fetched_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    parser_notes: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        payload = asdict(self)
        payload["claims"] = [claim.to_dict() for claim in self.claims]
        payload["inventors"] = list(self.inventors)
        payload["parser_notes"] = list(self.parser_notes)
        return payload


def _report(callback: ProgressCallback | None, progress: int, stage: str, detail: str) -> None:
    if callback is not None:
        callback(max(0, min(100, int(progress))), stage, detail)


def _check_cancel(cancel_event: threading.Event | None) -> None:
    if cancel_event is not None and cancel_event.is_set():
        raise PatentSourceError("Patent loading was canceled. No request continues in the background.")


def fetch_patent_document(
    value: str,
    *,
    timeout_seconds: int = 60,
    progress: ProgressCallback | None = None,
    cancel_event: threading.Event | None = None,
    client: httpx.Client | None = None,
) -> PatentDocument:
    """Fetch one supported patent URL and reconstruct complete numbered claims.

    Redirects are followed manually so every network hop must remain on the explicit
    Google Patents / Justia allowlist. This prevents an allowlisted page from silently
    redirecting the local reader to an unrelated host.
    """

    _report(progress, 3, "Validating patent URL", "Checking the host, protocol, path, and size limits.")
    url = normalize_patent_url(value)
    _check_cancel(cancel_event)

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (X11; Ubuntu; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 PatentBraker/5.0"
        ),
        "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.7",
        "Accept-Language": "en-US,en;q=0.8",
        "Cache-Control": "no-cache",
    }
    owns_client = client is None
    active_client = client or httpx.Client(
        follow_redirects=False,
        timeout=httpx.Timeout(float(timeout_seconds), connect=min(25.0, float(timeout_seconds))),
        headers=headers,
        limits=httpx.Limits(max_connections=4, max_keepalive_connections=2),
    )
    try:
        _report(progress, 10, "Connecting securely", "Opening a direct HTTPS connection to the patent provider.")
        try:
            current_url = url
            raw = b""
            final_url = url
            response_encoding = "utf-8"
            for redirect_index in range(6):
                _check_cancel(cancel_event)
                with active_client.stream("GET", current_url, follow_redirects=False) as response:
                    if response.status_code in {301, 302, 303, 307, 308}:
                        location = response.headers.get("location", "").strip()
                        if not location:
                            raise PatentSourceError("The patent provider returned a redirect without a destination.")
                        try:
                            next_url = normalize_patent_url(urljoin(current_url, location))
                        except ValueError as exc:
                            raise PatentSourceError(
                                "The patent provider redirected to an unsupported host or page, so the response was blocked."
                            ) from exc
                        if redirect_index >= 5:
                            raise PatentSourceError("The patent provider exceeded the five-redirect safety limit.")
                        current_url = next_url
                        _report(
                            progress,
                            min(16, 11 + redirect_index),
                            "Following validated provider redirect",
                            "The next network hop remains on the supported patent-provider allowlist.",
                        )
                        continue

                    final_url = normalize_patent_url(str(response.url))
                    final_host = (urlparse(final_url).hostname or "").lower()
                    if final_host not in SUPPORTED_HOSTS:
                        raise PatentSourceError(
                            "The patent provider redirected to an unsupported host, so the response was blocked."
                        )
                    if response.status_code >= 400:
                        if response.status_code in {403, 429}:
                            raise PatentSourceError(
                                f"The patent provider returned HTTP {response.status_code} and did not allow the automated reader. "
                                "Open the source page in your normal browser, then use Paste claim text instead."
                            )
                        raise PatentSourceError(f"The patent provider returned HTTP {response.status_code}.")
                    if 300 <= response.status_code < 400:
                        raise PatentSourceError(f"The patent provider returned unsupported redirect status HTTP {response.status_code}.")

                    content_type = response.headers.get("content-type", "").lower()
                    if content_type and not any(token in content_type for token in ("text/html", "application/xhtml+xml")):
                        raise PatentSourceError(
                            f"The URL returned {content_type.split(';', 1)[0] or 'a non-HTML file'}, not a patent web page."
                        )
                    declared = response.headers.get("content-length", "").strip()
                    if declared.isdigit() and int(declared) > MAX_PATENT_HTML_BYTES:
                        raise PatentSourceError("The patent page is larger than the 16 MB safety limit.")

                    chunks: list[bytes] = []
                    total = 0
                    _report(progress, 18, "Downloading patent page", "Receiving the public patent HTML with a 16 MB safety limit.")
                    for chunk in response.iter_bytes(131_072):
                        _check_cancel(cancel_event)
                        total += len(chunk)
                        if total > MAX_PATENT_HTML_BYTES:
                            raise PatentSourceError("The patent page exceeded the 16 MB safety limit while downloading.")
                        chunks.append(chunk)
                        if declared.isdigit() and int(declared) > 0:
                            fraction = min(1.0, total / int(declared))
                            _report(
                                progress,
                                18 + round(27 * fraction),
                                "Downloading patent page",
                                f"Received {total / 1_000_000:.1f} MB of {int(declared) / 1_000_000:.1f} MB.",
                            )
                        elif total:
                            _report(
                                progress,
                                min(43, 20 + total // 400_000),
                                "Downloading patent page",
                                f"Received {total / 1_000_000:.1f} MB.",
                            )
                    raw = b"".join(chunks)
                    response_encoding = response.encoding or "utf-8"
                    break
            else:  # pragma: no cover - defensive; loop exits via break or explicit error
                raise PatentSourceError("The patent provider exceeded the redirect safety limit.")
        except PatentSourceError:
            raise
        except httpx.TimeoutException as exc:
            raise PatentSourceError(
                f"The patent page did not finish within {timeout_seconds} seconds. Check the connection, VPN, or provider availability, then retry."
            ) from exc
        except httpx.RequestError as exc:
            raise PatentSourceError(
                f"The patent page could not be reached ({exc.__class__.__name__}). Check DNS, firewall, proxy, or VPN settings, then retry."
            ) from exc

        _check_cancel(cancel_event)
        _report(progress, 50, "Parsing patent metadata", "Reading the title, publication number, abstract, and bibliographic fields.")
        try:
            html_text = raw.decode(response_encoding, errors="replace")
        except LookupError:
            html_text = raw.decode("utf-8", errors="replace")
        document = parse_patent_html(html_text, final_url, progress=progress)
        _report(
            progress,
            100,
            "Patent ready",
            f"Reconstructed {len(document.claims)} complete numbered claim(s).",
        )
        return document
    finally:
        if owns_client:
            active_client.close()

def parse_patent_html(
    html_text: str,
    source_url: str,
    *,
    progress: ProgressCallback | None = None,
) -> PatentDocument:
    if not html_text.strip():
        raise PatentSourceError("The patent provider returned an empty page.")
    soup = BeautifulSoup(html_text, "html.parser")
    for unwanted in soup(["script", "style", "noscript", "svg", "template"]):
        unwanted.decompose()

    title = _metadata(soup, ["citation_title", "DC.title", "dc.title", "og:title"])
    if not title:
        heading = soup.find(["h1", "h2"])
        title = clean_claim_text(heading.get_text(" ", strip=True)) if isinstance(heading, Tag) else "Patent document"
    title = re.sub(r"\s*[-|]\s*(Google Patents|Justia Patents).*$", "", title, flags=re.IGNORECASE).strip()

    publication = _metadata(
        soup,
        [
            "citation_patent_publication_number",
            "DC.relation",
            "dc.relation",
            "citation_publication_number",
        ],
    )
    if not publication:
        match = re.search(r"/patent/([A-Za-z]{0,4}\d+[A-Za-z]\d?)", source_url)
        publication = match.group(1).upper() if match else ""

    abstract = _extract_abstract(soup)
    inventors = tuple(_all_metadata(soup, ["DC.contributor", "dc.contributor", "citation_inventor"])[:30])
    assignee = _metadata(soup, ["DC.contributor.assignee", "dc.contributor.assignee", "citation_assignee"])
    filing_date = _metadata(soup, ["DC.date", "dc.date", "citation_filing_date"])
    publication_date = _metadata(soup, ["citation_publication_date", "DC.date.issued", "dc.date.issued"])

    _report(progress, 62, "Reconstructing complete claims", "Finding numbered claims and joining every continuation paragraph.")
    claims, notes = _extract_claims(soup)
    if not claims:
        raise PatentSourceError(
            "No complete numbered claims could be reconstructed from this page. The provider may have changed its layout or returned an interstitial page. "
            "Open the source page normally and use Paste claim text instead."
        )
    if len(claims) > MAX_PATENT_CLAIMS:
        raise PatentSourceError("The page produced more than 500 claim records and was rejected as malformed.")

    _report(progress, 86, "Validating claim boundaries", "Checking numbering, duplicate containers, dependencies, and claim-size limits.")
    validated: list[PatentClaim] = []
    for claim in claims:
        text = clean_claim_text(claim.text)
        if len(text) < 20:
            continue
        if len(text) > MAX_CLAIM_CHARACTERS:
            raise PatentSourceError(
                f"Claim {claim.number} exceeds the {MAX_CLAIM_CHARACTERS:,}-character claim safety limit."
            )
        validated.append(PatentClaim(claim.number, text, _dependent_claim_numbers(text, claim.number)))
    if not validated:
        raise PatentSourceError("The page contained numbered fragments but no complete patent claim text.")

    seen: set[int] = set()
    deduped: list[PatentClaim] = []
    for claim in sorted(validated, key=lambda item: item.number):
        if claim.number not in seen:
            deduped.append(claim)
            seen.add(claim.number)
    numbers = [item.number for item in deduped]
    if numbers and numbers[0] != 1:
        notes.append(f"The first reconstructed claim number is {numbers[0]}, not 1.")
    gaps = [number for number in range(numbers[0], numbers[-1] + 1) if number not in seen] if numbers else []
    if gaps and len(gaps) <= 15:
        notes.append("Claim-number gaps detected: " + ", ".join(str(value) for value in gaps))

    return PatentDocument(
        source_url=source_url,
        title=title or "Patent document",
        publication_number=publication,
        abstract=abstract,
        claims=tuple(deduped),
        inventors=inventors,
        assignee=assignee,
        filing_date=filing_date,
        publication_date=publication_date,
        parser_notes=tuple(dict.fromkeys(notes)),
    )


def _metadata(soup: BeautifulSoup, names: Iterable[str]) -> str:
    lowered = {name.casefold() for name in names}
    for tag in soup.find_all("meta"):
        key = str(tag.get("name") or tag.get("property") or "").casefold()
        if key in lowered:
            value = clean_claim_text(str(tag.get("content") or ""))
            if value:
                return value
    return ""


def _all_metadata(soup: BeautifulSoup, names: Iterable[str]) -> list[str]:
    lowered = {name.casefold() for name in names}
    values: list[str] = []
    for tag in soup.find_all("meta"):
        key = str(tag.get("name") or tag.get("property") or "").casefold()
        if key in lowered:
            value = clean_claim_text(str(tag.get("content") or ""))
            if value and value not in values:
                values.append(value)
    return values


def _extract_abstract(soup: BeautifulSoup) -> str:
    meta = _metadata(soup, ["DC.description", "dc.description", "description", "og:description"])
    selectors = [
        "[itemprop='abstract']",
        "section.abstract",
        "div.abstract",
        "#abstract",
        ".patent-abstract",
    ]
    candidates: list[str] = [meta] if meta else []
    for selector in selectors:
        for element in soup.select(selector):
            value = clean_claim_text(element.get_text(" ", strip=True))
            value = re.sub(r"^abstract\s*", "", value, flags=re.IGNORECASE)
            if value:
                candidates.append(value)
    if not candidates:
        return ""
    return max(candidates, key=len)[:20_000]


def _extract_claims(soup: BeautifulSoup) -> tuple[list[PatentClaim], list[str]]:
    notes: list[str] = []
    by_number: dict[int, str] = {}

    # High-confidence provider containers. Taking the longest record for each number
    # collapses duplicate desktop/mobile and nested wrappers without truncating text.
    selectors = [
        "[itemprop='claims'] .claim",
        "[itemprop='claims'] [id^='CLM-']",
        "section.claims .claim",
        "div.claims .claim",
        "#claims .claim",
        ".claims-section .claim",
        "article .claim",
    ]
    for selector in selectors:
        for element in soup.select(selector):
            _add_claim_candidate(by_number, element)

    # Google Patents sometimes marks each numbered record directly with itemprop.
    for element in soup.select("[itemprop='claims']"):
        for candidate in _candidate_claim_blocks(element):
            _add_claim_candidate(by_number, candidate)

    # If provider-specific records are sparse, parse the text under a Claims heading.
    if len(by_number) < 2:
        section = _find_claims_section(soup)
        if section is not None:
            section_text = _section_block_text(section)
            for number, text in _split_numbered_claims(section_text):
                _keep_longest(by_number, number, text)
            if not by_number:
                single = _single_unnumbered_design_claim(section_text)
                if single:
                    _keep_longest(by_number, 1, single)
                    notes.append("A single unnumbered design-patent claim was normalized as claim 1.")
            if by_number:
                notes.append("Claims were reconstructed from the document's Claims section.")

    # Last bounded fallback: look at likely claim-bearing blocks in the document.
    if not by_number:
        likely: list[str] = []
        for element in soup.find_all(["p", "div", "li"]):
            classes = " ".join(element.get("class", []))
            identifier = str(element.get("id") or "")
            if "claim" not in (classes + " " + identifier).casefold():
                continue
            text = clean_claim_text(element.get_text(" ", strip=True))
            if text:
                likely.append(text)
        for number, text in _split_numbered_claims(BLOCK_SEPARATOR.join(likely)):
            _keep_longest(by_number, number, text)
        if by_number:
            notes.append("Claims were reconstructed using the generic claim-container fallback.")

    claims = [PatentClaim(number, text) for number, text in by_number.items()]
    claims.sort(key=lambda item: item.number)
    return claims, notes


def _candidate_claim_blocks(root: Tag) -> list[Tag]:
    candidates: list[Tag] = []
    for element in root.find_all(["div", "p", "li", "claim"], recursive=True):
        if not isinstance(element, Tag):
            continue
        attrs = " ".join(
            [
                str(element.get("id") or ""),
                " ".join(element.get("class", [])),
                str(element.get("num") or ""),
            ]
        ).casefold()
        text = clean_claim_text(element.get_text(" ", strip=True))
        if not text:
            continue
        if "claim" in attrs or CLAIM_START_RE.match(text):
            # Avoid a parent wrapper that contains several separately numbered descendants.
            starts = re.findall(r"(?:^|\n)\s*\d{1,4}[\.\):]\s+", element.get_text("\n", strip=True))
            if len(starts) <= 1:
                candidates.append(element)
    return candidates


def _add_claim_candidate(by_number: dict[int, str], element: Tag) -> None:
    text = clean_claim_text(element.get_text(" ", strip=True))
    number = _claim_number(element, text)
    if number is None:
        return
    stripped = _strip_claim_prefix(text, number)
    if stripped:
        _keep_longest(by_number, number, f"{number}. {stripped}")


def _claim_number(element: Tag, text: str) -> int | None:
    for key in ("num", "data-num", "data-claim-number"):
        value = str(element.get(key) or "").strip()
        if value.isdigit():
            return int(value)
    identifier = str(element.get("id") or "")
    match = re.search(r"(?:CLM[-_]?|claim[-_]?)(0*\d{1,6})(?!\d)", identifier, flags=re.IGNORECASE)
    if match:
        parsed = int(match.group(1))
        if 0 < parsed <= 9999:
            return parsed
    leading = CLAIM_START_RE.match(text)
    return int(leading.group(1)) if leading else None


def _strip_claim_prefix(text: str, number: int) -> str:
    return re.sub(rf"^\s*{number}\s*[\.\):]\s*", "", text, count=1).strip()


def _keep_longest(by_number: dict[int, str], number: int, text: str) -> None:
    if number <= 0 or number > 9999:
        return
    cleaned = clean_claim_text(text)
    if not cleaned:
        return
    existing = by_number.get(number, "")
    if len(cleaned) > len(existing):
        by_number[number] = cleaned


def _find_claims_section(soup: BeautifulSoup) -> Tag | None:
    for element in soup.find_all(["section", "div", "article"]):
        attrs = (str(element.get("id") or "") + " " + " ".join(element.get("class", []))).casefold()
        if re.search(r"\bclaims?\b", attrs):
            text = clean_claim_text(element.get_text(" ", strip=True))
            if re.search(r"\b1\s*[\.\):]\s+", text):
                return element
    for heading in soup.find_all(re.compile(r"^h[1-6]$")):
        label = clean_claim_text(heading.get_text(" ", strip=True)).casefold().rstrip(":")
        if label in SECTION_HEADINGS or label.startswith("claims"):
            wrapper = heading.find_parent(["section", "article"])
            if isinstance(wrapper, Tag):
                wrapper_attrs = (
                    str(wrapper.get("id") or "") + " " + " ".join(wrapper.get("class", []))
                ).casefold()
                if re.search(r"\bclaims?\b", wrapper_attrs):
                    return wrapper
            container = soup.new_tag("div")
            for sibling in heading.next_siblings:
                if isinstance(sibling, Tag) and sibling.name and re.fullmatch(r"h[1-6]", sibling.name):
                    break
                if isinstance(sibling, Tag):
                    fragment = BeautifulSoup(str(sibling), "html.parser")
                    for child in list(fragment.contents):
                        container.append(child)
            return container
    return None


def _section_block_text(section: Tag) -> str:
    blocks: list[str] = []
    for element in section.find_all(["p", "div", "li", "claim"], recursive=True):
        if not isinstance(element, Tag):
            continue
        # Use leaf-ish blocks so wrapper text does not duplicate all descendants.
        if element.find(["p", "div", "li", "claim"], recursive=False):
            continue
        text = clean_claim_text(element.get_text(" ", strip=True))
        if text and text.casefold().rstrip(":") not in SECTION_HEADINGS:
            blocks.append(text)
    if not blocks:
        blocks = [clean_claim_text(section.get_text("\n", strip=True))]
    return BLOCK_SEPARATOR.join(blocks)


def _split_numbered_claims(block_text: str) -> list[tuple[int, str]]:
    lines = [clean_claim_text(line) for line in block_text.splitlines() if clean_claim_text(line)]
    results: list[tuple[int, str]] = []
    current_number: int | None = None
    parts: list[str] = []

    def flush() -> None:
        nonlocal current_number, parts
        if current_number is not None and parts:
            combined = clean_claim_text(" ".join(parts))
            combined = _strip_claim_prefix(combined, current_number)
            if combined:
                results.append((current_number, f"{current_number}. {combined}"))
        current_number = None
        parts = []

    for line in lines:
        match = CLAIM_START_RE.match(line)
        if match:
            flush()
            current_number = int(match.group(1))
            parts = [match.group(2)]
        elif current_number is not None:
            lower = line.casefold().rstrip(":")
            if lower in STOP_HEADINGS:
                flush()
                break
            parts.append(line)
    flush()
    return results


def _single_unnumbered_design_claim(section_text: str) -> str:
    """Recognize the one unnumbered claim used by many design patents."""

    cleaned = clean_claim_text(section_text)
    cleaned = re.sub(r"^(?:claims?|what is claimed is)\s*:?\s*", "", cleaned, flags=re.IGNORECASE)
    if not cleaned or len(cleaned) < 20 or CLAIM_START_RE.match(cleaned):
        return ""
    if not re.search(r"\b(?:ornamental design|what is claimed|we claim|i claim)\b", section_text, re.IGNORECASE):
        return ""
    return f"1. {cleaned}"


def _dependent_claim_numbers(text: str, own_number: int) -> tuple[int, ...]:
    head = text[:500]
    found: list[int] = []
    for match in DEPENDENCY_RE.finditer(head):
        for value in NUMBER_RE.findall(match.group(1)):
            number = int(value)
            if 0 < number < own_number and number not in found:
                found.append(number)
    return tuple(found)
