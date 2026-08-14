# Technical Notes — Patent Braker 5.2.0

## Runtime architecture

Patent Braker is a Python application with a responsive browser interface served by `ThreadingHTTPServer` on `127.0.0.1`. A random available port is selected unless a port is explicitly supplied. The normal browser handles rendering; the application contains no embedded browser or application-owned graphics stack.

The launcher creates `.venv`, installs exact runtime pins, performs a bounded health check, and starts `python -m patent_braker` directly from the extracted release folder. It deliberately avoids an editable self-install so setuptools cannot add egg-info or build metadata to the customer-visible application tree. Python bytecode writing is disabled by the launcher.

## Local security model

- Loopback-only server binding.
- Owner-private runtime metadata and instance lock.
- High-entropy authenticated bootstrap URL.
- HttpOnly, SameSite=Strict local authentication cookie.
- Separate CSRF token required for every state-changing request.
- Host-header allowlist for `127.0.0.1`, `localhost`, and loopback IPv6 syntax.
- Content Security Policy restricting scripts, styles, connections, images, objects, forms, and framing.
- `X-Frame-Options: DENY`, `nosniff`, no-referrer policy, same-origin resource/opener policies, and restrictive Permissions Policy.
- Two-megabyte local JSON request limit.
- Normalized static-asset path handling that rejects traversal.
- Safe DOM construction without `innerHTML`, `eval`, dynamic functions, or browser storage.

The bootstrap URL is stored in owner-private runtime metadata so a verified second launcher invocation can reopen the already-running local instance. Treat the launching user account as the security boundary.

## Provider boundary

The API key is loaded by Python from `OpenAI_API_Key`, validated, and never inserted into HTML or JavaScript. OpenAI clients use explicit timeouts and `max_retries=0` so progress timing is not extended by hidden SDK retries. Structured operations validate completion/refusal status before JSON extraction and Pydantic validation. Requests use `store=False`.

Output-limit recovery uses adaptive ceilings, staged claim mapping, section-level subdivision, exact-text alignment, and bounded local reconstruction where supported. Authentication, permission, quota, model-access, refusal, and connectivity failures remain visible rather than being hidden by local fallback.

## Patent retrieval

Only supported HTTPS Google Patents and Justia hosts are accepted. Retrieval applies redirect validation, timeout limits, response-size limits, content-type checks, and claim-section reconstruction. Complete numbered claims are built by associating continuation paragraphs with their starting claim and stopping at the next claim or document boundary.

## Data model

A project preserves:

- Patent metadata and claims.
- Selected claim and parent-claim context.
- Atomic and broad claim analysis.
- Named workstreams.
- Immutable candidate records.
- Candidate explanations.
- Conflict-aware claim assemblies.
- Strategic Patent Intelligence reports.
- Prior-art evidence reports and manual references.
- Versioned filing-readiness packages.
- Project activity history.

State mutations are protected by a reentrant lock. Autosaves use owner-private directories and atomic, flushed file replacement. Limits bound claim size, request size, project size, workstreams, candidates, assemblies, reports, and stored alternatives.

## Recent-project cleanup

Saved project cards are reconstructed from regular, direct-child JSON files under `${XDG_DATA_HOME:-$HOME/.local/share}/Patent_Braker/sessions`. Symbolic links, hidden entries, nested files, special files, malformed projects, and oversized projects are ignored or rejected.

`clear_recent_projects.sh` uses only the Python standard library, works before `.venv` exists, and removes only those direct regular JSON project files. The command refuses to run while Patent Braker holds its instance lock unless the already-authenticated local service invokes the same bounded cleanup internally. It preserves the API key, settings, runtime metadata, logs, diagnostics, exports, application files, and `.venv`. `--dry-run` reports the exact affected paths without deletion; noninteractive deletion requires `--yes`. Directory metadata is flushed after deletion where supported.

## Background jobs

A four-worker job manager supports concurrent design plans and other provider operations. Jobs expose queued/running/completed/failed/canceled state, progress, timing, estimated completion, technical details, and a hard timeout. Created and finished callbacks update case/workstream job references exactly once. The check-and-register window for one workstream is serialized so simultaneous repeat requests reuse a single active generation job while different workstreams remain parallel. Browser polling is also one-loop-per-job. Late results from canceled, timed-out, or stale-claim work are discarded. Workstream job identifiers are process-local and are never persisted into saved projects.

## Claim assembly

Candidate edits are aligned to exact source spans. Non-overlapping edits are applied deterministically. Overlap groups become explicit conflicts with candidate-specific replacement options and a custom resolution. An assembly cannot be accepted while a conflict is unresolved. Consequential adjacent wording can be included only when the candidate explicitly marks that exact context as necessary for grammar, antecedent basis, or downstream references.

## Exports and logging

JSON and Markdown exports preserve the project history and context represented in the persisted schema. They do not constitute full provider-request reproducibility: model configuration, provider response identifiers, prompt/schema revisions, and per-operation generation timestamps are not all retained. Markdown control characters and HTML are neutralized for untrusted content. Logs rotate in an owner-private directory and avoid claims, API keys, request headers, bootstrap URLs, and provider response bodies. Diagnostics are privacy-filtered.

## Build and release checks

The source release includes deterministic unit, integration, security, parser, state, API-contract, workflow, responsive-UI, and rendered-browser tests. [`docs/REPOSITORY_VALIDATION_REPORT.md`](docs/REPOSITORY_VALIDATION_REPORT.md) records the measured results and environmental boundaries for this repository build.
