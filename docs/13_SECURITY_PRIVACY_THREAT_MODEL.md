# Security, Privacy, and Threat Model

## 1. Scope

Patent Braker is a single-user localhost application, not hosted multi-tenant software. Its security goals are to protect the API key and project data, require authenticated same-origin local actions, constrain outbound fetching, avoid executing remote HTML, and store data privately.

## 2. Protected assets

API key; patent URLs/claims; user goals/concerns/constraints/notes; maps/candidates; strategy/prior-art/filing records; settings/sessions/exports; bootstrap/authentication tokens; logs/diagnostics.

## 3. Trust boundaries

1. Ubuntu account and filesystem permissions.
2. Browser ↔ authenticated loopback server.
3. Server ↔ allowlisted patent providers.
4. Server ↔ OpenAI over TLS.
5. Server ↔ private XDG storage.
6. Untrusted source/model text ↔ safe DOM rendering.

## 4. Local exposure

The server binds only `127.0.0.1`, uses a random port, validates the Host header, and is not intended for LAN/WAN exposure. The runtime bootstrap URL is sensitive while the process runs.

## 5. Authentication and CSRF

A cryptographically random token is compared in constant time and exchanged for an HttpOnly, SameSite=Strict `pb_auth` cookie with 43,200-second max age; the browser is redirected to a token-free URL. A separate CSRF token in authenticated page metadata must be sent on every POST.

This protects against casual unauthenticated local/cross-site requests, not malware or browser compromise under the same OS user.

## 6. HTTP headers and body limits

Responses use restrictive CSP, nosniff, frame denial, no-referrer, cross-origin policies, permissions restrictions, and appropriate cache controls. JSON requests must be objects and stay within the 2 MB body limit.

## 7. Front-end injection controls

The dependency-free SPA uses DOM construction and `textContent`, no `innerHTML` for untrusted material, no eval/dynamic Function/document.write, no local/session storage, no third-party analytics/scripts/fonts, and same-origin API calls.

## 8. Key controls

The key file is limited to 2,048 bytes, must begin `sk-`, rejects whitespace and `=`, is expected/set to 0600, is read only by Python, and is absent from browser state, exports, sessions, diagnostics, logs, and published archives. The release placeholder is empty.

## 9. Filesystem controls

XDG settings/data directories are owner-private. Writes use temporary files, flush/fsync, permission setting, and atomic replacement. Recent-project operations inspect only direct regular JSON files in the dedicated sessions directory; they avoid recursion, symlinks, special entries, hidden/traversal paths, and refuse CLI cleanup while the app lock is held.

## 10. Session integrity

Session files are JSON, limited to 32 MB, validated/migrated through strict data models, bounded collections/strings, and transient job stripping. No pickle/code deserialization is used. Stale revisions are rejected.

## 11. Patent fetch threat controls

Host allowlist, HTTPS normalization, credential/port rejection, redirect revalidation, content/size/time limits, no script execution, and manual fallback address SSRF, malicious redirects, oversized content, and remote-code risk.

## 12. Prompt injection

Source content is delimited as untrusted data, the key is never in model context, schemas constrain output, local exact alignment/quality checks run, requests are bounded, refusals/incomplete outputs are handled, and logs are body-safe. Semantic adversarial influence remains a residual risk; human review is mandatory.

## 13. Logging and diagnostics

Private rotating logs avoid key, request headers, raw token-bearing target, request/provider bodies, and complete claim text. Diagnostics are privacy-filtered but must be reviewed before sharing.

## 14. Threat table

| Threat | Controls | Residual risk |
|---|---|---|
| LAN access | loopback bind | same-user malware |
| CSRF | SameSite + CSRF header | browser compromise/extensions |
| DNS rebinding/Host abuse | Host allowlist | platform bugs |
| XSS | textContent + CSP | future unsafe sink regression |
| API-key disclosure | Python-only private file | OS compromise/manual sharing |
| SSRF | host/redirect allowlist | provider-host compromise |
| Resource abuse | body/claim/URL/session/response limits | pressure within limits |
| Prompt injection | untrusted framing/schema/validation | semantic influence |
| Data corruption | atomic writes/validation | disk loss, deletion, malware |
| Stale result | revision/snapshot checks | human semantic review still needed |
| Duplicate generation | lock/active-job reuse | naturally similar provider output |
| Archive contamination | clean tree/manifests | post-download modification |

## 15. Operational recommendations

Use a dedicated secured Ubuntu account/device, full-disk encryption, restricted browser extensions, current patches, a least-privilege budgeted OpenAI project/key, approved encrypted backups, reviewed diagnostics, and completed incident/privacy/retention/DPA terms before commercial deployment.

## 16. Security regression list

Verify loopback bind, invalid Host rejection, unauthenticated API rejection, token not logged/cached, cookie flags, CSRF on all POSTs, traversal/symlink/special-file rejection, body limit, unsupported patent host/redirect rejection, no unsafe JS sinks, key absent from public surfaces/archives, security headers, stale/canceled result discard, manifest, and permissions.
