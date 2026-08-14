from __future__ import annotations

import threading

import httpx
import pytest

from patent_braker.patent_source import PatentSourceError, fetch_patent_document, parse_patent_html


GOOGLE = """
<html><head><meta name="citation_title" content="Complete claim example">
<meta name="citation_patent_publication_number" content="US1234567A1"></head><body>
<section itemprop="claims">
 <div class="claim" id="CLM-00001"><div class="claim-num">1.</div>
  <div class="claim-text">A system comprising:</div>
  <div class="claim-text">an emitter configured to emit a pulse;</div>
  <div class="claim-text">a detector configured to receive a reflection; and</div>
  <div class="claim-text">a processor configured to determine distance from elapsed time.</div></div>
 <div class="claim" id="CLM-00002"><div class="claim-num">2.</div>
  <div class="claim-text">The system of claim 1, wherein the pulse is coded.</div></div>
</section><h2>References Cited</h2><p>Not claim text.</p></body></html>
"""

JUSTIA = """
<html><head><title>Controller Patent | Justia Patents</title></head><body>
<h2>Claims</h2><div class="claims">
<p>1. A controller comprising:</p><p>a memory storing instructions;</p>
<p>a processor executing the instructions to produce an output.</p>
<p>2. The controller of claim 1, wherein the output is encrypted.</p>
</div><h2>Description</h2><p>Unrelated description.</p></body></html>
"""


def test_google_claim_is_complete() -> None:
    doc = parse_patent_html(GOOGLE, "https://patents.google.com/patent/US1234567A1")
    assert len(doc.claims) == 2
    assert doc.claims[0].text == (
        "1. A system comprising: an emitter configured to emit a pulse; "
        "a detector configured to receive a reflection; and a processor configured to determine distance from elapsed time."
    )
    assert doc.claims[1].dependent_on == (1,)
    assert "References Cited" not in doc.claims[-1].text


def test_justia_continuations_join_and_stop_at_next_claim() -> None:
    doc = parse_patent_html(JUSTIA, "https://patents.justia.com/patent/controller")
    assert doc.claims[0].text == "1. A controller comprising: a memory storing instructions; a processor executing the instructions to produce an output."
    assert doc.claims[1].text == "2. The controller of claim 1, wherein the output is encrypted."
    assert "Description" not in doc.claims[1].text


def test_duplicate_parent_wrapper_keeps_complete_individual_records() -> None:
    html = """<html><body><h2>Claims</h2><div class='claim-wrapper'>
    <div class='claim' id='claim-1'><p>1. A long device comprising:</p><p>a first module;</p><p>a second module; and</p><p>a controller coupling the modules.</p></div>
    <div class='claim' id='claim-2'><p>2. The device of claim 1, wherein the controller is redundant.</p></div>
    </div><h2>Detailed Description</h2></body></html>"""
    doc = parse_patent_html(html, "https://patents.google.com/patent/US1")
    assert [c.number for c in doc.claims] == [1, 2]
    assert "2. The device" not in doc.claims[0].text
    assert "a controller coupling" in doc.claims[0].text


def test_single_design_claim() -> None:
    html = """<html><body><h2>Claims</h2><p>The ornamental design for a display panel, as shown and described.</p><h2>Description</h2></body></html>"""
    doc = parse_patent_html(html, "https://patents.justia.com/patent/display")
    assert len(doc.claims) == 1
    assert doc.claims[0].text.startswith("1. The ornamental design")


def test_empty_or_nonclaim_page_rejected() -> None:
    with pytest.raises(PatentSourceError, match="empty"):
        parse_patent_html("", "https://patents.google.com/patent/US1")
    with pytest.raises(PatentSourceError, match="No complete numbered claims"):
        parse_patent_html("<html><body><h1>Access check</h1></body></html>", "https://patents.google.com/patent/US1")


def test_fetch_happy_path_with_mock_transport() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "patents.google.com"
        return httpx.Response(200, headers={"content-type": "text/html; charset=utf-8"}, text=GOOGLE, request=request)
    with httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False) as client:
        doc = fetch_patent_document("https://patents.google.com/patent/US1234567A1", client=client)
    assert doc.publication_number == "US1234567A1"
    assert len(doc.claims) == 2


def test_fetch_validated_redirect() -> None:
    calls = []
    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        if len(calls) == 1:
            return httpx.Response(302, headers={"location": "/patent/US2"}, request=request)
        return httpx.Response(200, headers={"content-type": "text/html"}, text=GOOGLE, request=request)
    with httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False) as client:
        doc = fetch_patent_document("https://patents.google.com/patent/US1", client=client)
    assert len(calls) == 2
    assert doc.source_url.endswith("/patent/US2")


def test_fetch_blocks_cross_host_redirect() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"location": "https://example.com/secret"}, request=request)
    with httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False) as client:
        with pytest.raises(PatentSourceError, match="unsupported host"):
            fetch_patent_document("https://patents.google.com/patent/US1", client=client)


@pytest.mark.parametrize("status", [403, 404, 429, 500])
def test_fetch_http_errors(status: int) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, headers={"content-type": "text/html"}, request=request)
    with httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False) as client:
        with pytest.raises(PatentSourceError, match=str(status)):
            fetch_patent_document("https://patents.google.com/patent/US1", client=client)


def test_fetch_rejects_non_html_and_oversize() -> None:
    def non_html(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, headers={"content-type": "application/pdf"}, content=b"x", request=request)
    with httpx.Client(transport=httpx.MockTransport(non_html), follow_redirects=False) as client:
        with pytest.raises(PatentSourceError, match="not a patent web page"):
            fetch_patent_document("https://patents.google.com/patent/US1", client=client)
    def oversized(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, headers={"content-type": "text/html", "content-length": "17000000"}, request=request)
    with httpx.Client(transport=httpx.MockTransport(oversized), follow_redirects=False) as client:
        with pytest.raises(PatentSourceError, match="16 MB"):
            fetch_patent_document("https://patents.google.com/patent/US1", client=client)


def test_fetch_cancellation_before_network() -> None:
    event = threading.Event(); event.set()
    with pytest.raises(PatentSourceError, match="canceled"):
        fetch_patent_document("https://patents.google.com/patent/US1", cancel_event=event)
