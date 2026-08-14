# System Architecture

## 1. Architectural summary

Patent Braker is a single-user, single-machine application composed of:

1. Ubuntu shell launcher.
2. Python virtual environment with exact dependencies.
3. One Python process running a loopback-only threaded HTTP server.
4. The user’s existing web browser.
5. In-memory case/job state plus owner-private JSON persistence.
6. Bounded outbound HTTP clients for patent sources and OpenAI.

The browser interface is served as static `index.html`, `app.css`, and `app.js`. All product data comes from same-origin JSON endpoints. There is no Node runtime in production.

## 2. Process topology

```mermaid
flowchart LR
    U[Ubuntu user] --> L[run_patent_braker.sh]
    L --> V[.venv + exact runtime dependencies]
    L --> P[python -m patent_braker]
    P --> S[ThreadingHTTPServer\n127.0.0.1:random port]
    S --> B[Normal desktop browser]
    B <--> A[Authenticated local JSON API]
    A --> C[CaseStore]
    A --> J[JobManager\n4 workers]
    J --> O[AIService / OpenAI Responses API]
    J --> F[Patent fetch/parser]
    C --> D[Owner-private JSON sessions]
    C --> E[JSON/Markdown exports]
```

See the standalone [`diagrams/01_system_architecture.mmd`](diagrams/01_system_architecture.mmd) source.

## 3. Launcher layer

`run_patent_braker.sh`:

- Resolves its own directory and exports `PATENT_BRAKER_ROOT`.
- Enables unbuffered output and disables Python bytecode writes.
- Implements help, version, prepare, repair, verify, diagnostics, no-open, and clear-projects modes.
- Detects a matching `.venv` by hashing `requirements.txt` and `pyproject.toml`.
- Reports overall and per-stage timing.
- Validates Ubuntu and Python 3.10+.
- Installs only missing Ubuntu packages.
- Uses a temporary official HTTPS apt source if configured mirrors fail; it does not rewrite `/etc/apt` sources.
- Supports Ubuntu Ports for ARM64 and other non-amd64 architectures.
- Creates `.venv`, installs pinned packages, and runs `pip check`.
- Performs a bounded local service smoke test.
- Starts `python -m patent_braker` or requested verifier mode.

## 4. Application bootstrap

`patent_braker.application.run`:

1. Acquires an exclusive `fcntl` lock in the owner data directory.
2. If the lock is held, verifies the stored loopback runtime URL and opens the existing instance.
3. Creates `PatentBrakerHTTPServer` on `127.0.0.1`, random port by default.
4. Writes private `runtime.json` with version, PID, port, and bootstrap URL.
5. Prints status and optionally opens the URL via `xdg-open`, `gio open`, or `webbrowser`.
6. Installs SIGINT/SIGTERM handlers.
7. Runs `serve_forever`.
8. On exit, closes the server, shuts down jobs, removes runtime metadata, unlocks, and prints safe-stop confirmation.

## 5. Local authentication sequence

```mermaid
sequenceDiagram
    participant L as Launcher
    participant S as Local server
    participant B as Browser
    L->>S: create_server()
    S-->>L: http://127.0.0.1:PORT/?token=RANDOM
    L->>B: open bootstrap URL
    B->>S: GET /?token=RANDOM
    S->>S: constant-time token compare
    S-->>B: 303 / + HttpOnly SameSite=Strict pb_auth cookie
    B->>S: GET /
    S-->>B: HTML containing separate CSRF meta token
    B->>S: POST /api/... + cookie + X-Patent-Braker-CSRF
    S-->>B: JSON response or background job ID
```

The bootstrap token is never logged. The cookie lifetime is 43,200 seconds. The token remains valid for the process lifetime, so the local URL must be treated as sensitive while the instance runs.

## 6. HTTP server

`PatentBrakerHTTPServer` subclasses `ThreadingHTTPServer` with daemon request threads. It owns a `LocalAppContext` containing settings, a four-worker `JobManager`, `CaseStore`, generation-registration lock, auth token, CSRF token, and shutdown callback.

The handler:

- Validates `Host` before processing.
- Allows unauthenticated `/health` and token bootstrap only.
- Requires cookie authentication for all application pages/assets/APIs.
- Requires CSRF for every POST.
- Enforces UTF-8 JSON object requests and a 2 MB limit.
- Provides no PUT/PATCH/DELETE methods.
- Sanitizes error messages and never logs request bodies.
- Adds CSP and other security headers to every response.

## 7. Front-end architecture

`app.js` is a dependency-free single-page application using a small DOM-construction helper. The global `ui` object holds:

- Application status/settings/recent sessions.
- Active case ID/data and current project view.
- Home mode and claim-map level.
- Separate atomic/broad search text.
- Selected lever and assembly candidate sets.
- Job records/callbacks/polling IDs.
- Modal focus and rendering state.

No browser localStorage/sessionStorage is used. Durable state lives in Python-owned JSON sessions.

Navigation uses history paths such as `/workbench/{case_id}` but the server always serves the same application shell for supported front-end routes.

## 8. Case state

`CaseStore` owns in-memory `CaseState` instances. A case includes:

- Source URL and parsed patent.
- Selected complete claim and claim number.
- Claim analysis and exact component spans.
- Legacy proposals/explanations.
- Workstreams.
- Candidate records and explanations.
- Assemblies.
- Strategic reports.
- Prior-art reports.
- Filing-package records.
- Activity events.
- Revision and job pointers.

Every mutation touches timestamps/revision, records an activity event when applicable, and autosaves when enabled.

## 9. Revision and stale-result protection

Long tasks snapshot the case revision before provider work. On completion, state mutation checks `expected_revision`. If the claim or project changed incompatibly, the late result is rejected rather than applied to a different context.

Candidate generation additionally snapshots selected IDs, objective, and constraints. Editing the plan while generation runs does not rewrite the candidate’s provenance.

## 10. Background jobs

`JobManager` uses `ThreadPoolExecutor(max_workers=4)`. A `Job` tracks:

- ID, kind, title.
- Queued/running/completed/failed/canceled/timed-out state.
- Percent, stage, detail.
- Typical minimum/maximum.
- Hard timeout.
- Queue/start/finish timestamps.
- Result or sanitized error.
- Cancel event.

The manager:

- Registers jobs before worker start.
- Supports creation/finish callbacks.
- Does not start hard-timeout countdown while queued.
- Expires running jobs after the hard deadline.
- Discards late results after cancellation/timeout.
- Notifies finish hooks once.
- Prunes older terminal jobs.

## 11. Patent-source boundary

`patent_source.fetch_patent_document` uses `httpx` with a fixed user agent, bounded timeouts, redirect controls, content-type checks, and a maximum response size. Every redirect target is normalized through the same allowlist. The parser uses BeautifulSoup but converts results into provider-neutral `PatentDocument` and `PatentClaim` records.

## 12. OpenAI boundary

`AIService` creates an official `OpenAI` client with:

- Key loaded from `OpenAI_API_Key`.
- Configured timeout plus 25-second connect timeout.
- `max_retries=0` to prevent hidden retry timing.
- `store=False` on Responses API calls.
- Strict JSON-schema output when supported.
- Compatibility fallback when schema format is rejected.
- Optional low reasoning/verbosity controls for supported models.

Every provider response is checked for incomplete, failed, canceled, or refusal status before text extraction/validation.

## 13. Claim mapping pipeline

```mermaid
flowchart TD
    A[Validate/normalize complete claim] --> B{Word count <= compact threshold?}
    B -- yes --> C[Compact overview + atomic + broad structured request]
    C --> D{Complete and valid?}
    D -- yes --> H[Normalize and local quality gate]
    D -- output limit/schema failure --> E[Staged mapping]
    B -- no --> E
    E --> F[Overview + broad request]
    E --> G[Contiguous atomic segments]
    G --> G1[Per-segment alignment/quality]
    G1 --> G2[Optional refinement]
    G2 --> G3[Subdivision or exact local fallback]
    F --> H
    G3 --> H
    H --> I[Sequential IDs, spans, score, cautions]
```

## 14. Candidate-generation pipeline

1. Load workstream snapshot.
2. Reuse an active same-workstream job if present.
3. Resolve selected components from analysis.
4. Supply up to 20 recent candidates as anti-duplication context.
5. Request one `MultiWorkaroundProposal` addressing every selected ID.
6. Validate coverage, exact removed text, non-overlap, and claim reconstruction.
7. Compare similarity with prior candidates.
8. Run one corrective attempt if needed.
9. Save immutable `CandidateRecord` and activity event.

## 15. Assembly pipeline

- Convert candidate edits to exact original-claim spans.
- Reject incomplete provenance or internally overlapping edits.
- Group connected overlaps across candidates.
- Apply single-candidate groups automatically.
- Create explicit conflict options for multi-candidate groups.
- Preserve prior conflict resolutions when the signature remains valid.
- Rebuild claim after each resolution.
- Allow acceptance only when no unresolved conflict remains.

## 16. Persistence

Settings:

```text
${XDG_CONFIG_HOME:-~/.config}/Patent_Braker/settings.json
```

Data:

```text
${XDG_DATA_HOME:-~/.local/share}/Patent_Braker/
├── sessions/
├── logs/
├── runtime.json      # process-only, removed on clean exit
└── patent_braker.instance.lock
```

Writes use temporary files, `fsync`, owner-private modes, and atomic `os.replace`.

## 17. Export architecture

JSON export serializes the public case plus version/legal notice. Markdown export is constructed server-side. Untrusted text is HTML-escaped and Markdown control prefixes/brackets/backticks/backslashes are neutralized.

## 18. Failure domains

- Ubuntu package mirror.
- Python package index.
- Browser auto-open policy.
- Local port availability.
- API key/account/model/quota/network.
- Patent provider HTML/layout/anti-bot behavior.
- Model output completion/schema quality.
- Local storage permissions/space.

Every domain has a targeted message, verifier, fallback, or documented external boundary.
