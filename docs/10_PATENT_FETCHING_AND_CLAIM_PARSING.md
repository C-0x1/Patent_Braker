# Patent Fetching and Complete-Claim Parsing

## 1. Objective

Patent Braker accepts a public Google Patents or Justia patent URL, downloads bounded HTML, and converts provider markup into provider-neutral complete numbered claims. Selecting any claim must represent the entire numbered claim, including all continuation paragraphs—not only the first visible paragraph.

## 2. Supported sources

Current allowlist:

- `patents.google.com`;
- `www.google.com` only through the Google Patents normalization path implemented by source;
- `patents.justia.com`.

Other hosts are rejected. Manual claim entry is permanent fallback.

## 3. URL validation

Validation covers nonempty text within the 4,096-character limit, HTTPS normalization, supported hostname, credentials rejection, malformed/nonstandard port rejection, ambiguous/dangerous URL rejection, and validation of every redirect target through the same allowlist. The local service is not a general network fetcher.

## 4. HTTP behavior

`fetch_patent_document` uses `httpx` with a fixed user agent, configured timeout, bounded connect/read/write/pool behavior, cancellation checks, progress callbacks, manually validated redirects, content-type checks, response-size limit, and decoding only after bounds pass.

Default patent timeout is 60 seconds (setting range 20–180). The current job hard timeout constant is 70 seconds.

## 5. Provider-neutral output

The parser emits a `PatentDocument` and `PatentClaim` records. The UI consumes normalized data, not provider DOM nodes. Remote scripts, styles, storage, and page behavior are never executed.

## 6. Reconstruction algorithm

1. Identify the claims section.
2. Find candidate numbered-claim starts.
3. Parse explicit leading claim numbers.
4. Begin one accumulator per numbered claim.
5. Append continuation blocks belonging to that claim.
6. Stop at the next numbered claim.
7. Stop at a recognized document-section boundary.
8. Normalize whitespace without changing word order.
9. Preserve punctuation and dependency language.
10. Deduplicate repeated/responsive copies, preferring the most complete record.
11. Order by claim number/source order.
12. Infer parent dependencies where supported.

## 7. Continuation paragraphs

A continuation is included when it belongs to the current claim and does not start another numbered claim or document section. The UI presents preconstructed claim cards; a browser text selection cannot silently replace the complete claim.

## 8. False-positive prevention

The parser must not combine claims merely because they share an unmarked wrapper, include headings/specification/footer material, treat specification paragraph numbers as claim numbers, prefer a shorter duplicate, create empty claims, or follow unsupported redirects.

Regression fixtures cover Google-like nested markup and generic/Justia-like sibling continuation markup.

## 9. Dependent-claim context

Selecting a complete claim stores that claim and starts mapping. Bounded parent-claim context may aid technical interpretation, but it is not legal claim construction and does not replace exact highlighting in the selected claim.

## 10. Failure behavior

Common causes are unsupported URL, network/DNS/TLS/proxy failure, timeout, unsafe redirect, consent/anti-bot response, non-HTML/oversized response, changed markup, or no reconstructable claims. The user can open the original page, copy the full claim, and use manual entry. All downstream workflows remain available.

## 11. Manual entry

Manual entry normalizes pasted claim text, enforces the 60,000-character claim limit, and creates a case without remote fetching. It is the recommended live acceptance test after the offline demo.

## 12. Security

Remote HTML is parsed as data, never executed. Output is rendered as text. Fetching is allowlisted, redirects are revalidated, size/type/time are bounded, links are filtered, and logs avoid response bodies/complete patent content.

## 13. Required parser tests

Include one-paragraph and multi-paragraph independent claims, nested continuations, dependent claims, several claims in one wrapper, duplicate responsive containers, final-claim boundaries, misleading headings/paragraph numbers, entity/whitespace normalization, malicious URL/redirect cases, non-HTML/oversized content, cancellation/timeout, no-claims results, and manual fallback.

## 14. Change-management rule

Provider markup can change without notice. Any parser heuristic change requires a redacted fixture and regression test. Never remove manual entry.
