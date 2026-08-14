# Patent Braker 5.2.0 — From-Scratch Reconstruction Blueprint

This document is the ordered engineering plan for reconstructing Patent Braker 5.2.0 from its verified requirements, contracts, schemas, tests, and design records. It complements the [engineering decision record](22_ENGINEERING_DECISION_RECORD.md), source catalogs, and [maintainer onboarding guide](25_MAINTAINER_ONBOARDING_GUIDE.md).

## Reconstruction contract

A reconstruction is not considered equivalent merely because it can call an AI model and display a patent claim. It must preserve the product’s current architecture, safety boundaries, user workflows, data invariants, visual language, recovery behavior, and release process.

### Non-negotiable product identity

- Product name: **Patent Braker**.
- Folder name: `Patent_Braker`.
- Current documented baseline: **5.2.0**.
- Primary platform: Ubuntu desktop.
- Runtime architecture: private Python service bound only to `127.0.0.1`, opened in the user’s normal browser.
- API key source: project-root file `OpenAI_API_Key`, containing exactly one key.
- Core role: engineering design-around ideation and patent-work-product organization, not legal advice or an issuance/non-infringement guarantee.
- UI direction: minimal, prompt-first, calm near-white surfaces, restrained purple primary actions, progressive disclosure, responsive down to 280 px.

## Phase 0 — Establish an authoritative baseline

1. Place the complete repository and documentation set under version control.
2. Verify the repository checksum manifest before making changes.
3. Identify the executable source and tests as the behavioral authority.
4. Preserve the engineering decision record, JSON schemas, demo records, design tokens, and current validation evidence.
5. Record which OpenAI models are available to the target account; do not silently change the default behavior if the exact model is unavailable.
6. Create an issue register for any unavoidable departure from this baseline.

**Gate:** a second engineer can locate the product brief, decision record, architecture, schemas, endpoint list, source catalogs, and executable tests using only the repository.

## Phase 1 — Establish the repository and packaging skeleton

Create this minimum tree:

```text
Patent_Braker/
├── OpenAI_API_Key
├── LICENSE
├── README.md
├── Usage_Instructions.md
├── SECURITY.md
├── PRIVACY.md
├── TECHNICAL_NOTES.md
├── RELEASE_NOTES_<version>.md
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── run_patent_braker.sh
├── run_patent_breaker.sh
├── install_patent_braker.sh
├── install_patent_breaker.sh
├── verify_installation.sh
├── clear_recent_projects.sh
├── create_desktop_shortcut.sh
├── assets/
├── patent_braker/
│   ├── __init__.py
│   ├── __main__.py
│   ├── application.py
│   ├── constants.py
│   ├── config.py
│   ├── secure_io.py
│   ├── logging_setup.py
│   ├── schemas.py
│   ├── text_utils.py
│   ├── patent_source.py
│   ├── prompts.py
│   ├── quality.py
│   ├── ai_service.py
│   ├── project_logic.py
│   ├── session_store.py
│   ├── state.py
│   ├── jobs.py
│   ├── html_render.py
│   ├── web_server.py
│   ├── verify.py
│   ├── maintenance.py
│   └── web/
│       ├── index.html
│       ├── app.css
│       └── app.js
└── tests/
```

Pin every runtime dependency exactly. Keep `OpenAI_API_Key` empty in published artifacts and mode `0600`. Keep shell scripts executable.

**Gate:** `python -m compileall`, `bash -n`, `node --check`, TOML parsing, and package-data checks succeed.

## Phase 2 — Implement private paths, configuration, and secure local I/O

Implement XDG-aware paths:

- Settings: `${XDG_CONFIG_HOME:-$HOME/.config}/Patent_Braker/settings.json`.
- Data root: `${XDG_DATA_HOME:-$HOME/.local/share}/Patent_Braker`.
- Projects: data-root `sessions/`.
- Logs: data-root `logs/`.
- Runtime metadata/lock: owner-private application data.

Required settings and bounds:

| Setting | Default | Accepted range |
|---|---:|---:|
| Model | `gpt-5.5` | syntactically valid model name, max 128 chars |
| API timeout | 180 s | 30–600 s |
| Maximum output | 16,000 tokens | 1,000–32,000 |
| Patent timeout | 60 s | 20–180 s |
| Autosave | true | Boolean |

Implement atomic writes with a same-directory temporary file, flush/fsync, private mode, and atomic replacement. Reject oversized settings/session/key files. Validate that the model field is not an API key or claim text.

**Gate:** tests demonstrate private directories, atomic writes, malformed-setting fallback, strict type handling, API-key format errors, and no secret logging.

## Phase 3 — Define exact domain models before business logic

Recreate the Pydantic models listed in `machine_readable/schema_index.json`. Important groups:

- Claim mapping: `ClaimComponent`, generated mapping models, `ClaimAnalysis`.
- Legacy single-lever proposal: `WorkaroundProposal`, `Tradeoff`, `DeepExplanation`.
- Coordinated design plan: `WorkaroundEdit`, `MultiWorkaroundProposal`, `CandidateRecord`, `Workstream`.
- Assembly: `AssemblyConflictOption`, `AssemblyConflict`, `ClaimAssembly`.
- Strategy: `StrategicPatentAssessment`, `CrossPatentPattern`, `RecommendedWorkstream`, `StrategicIntelligenceReport`, record wrapper.
- Evidence: `PriorArtReference`, `PriorArtReport`, record wrapper.
- Filing: `FilingClaimDraft`, `SupportMatrixRow`, `FilingPackage`, record wrapper.
- Activity/audit: `ActivityEvent`.

Essential invariants:

- Component IDs are unique and ordered.
- Atomic and broad components can coexist in one plan.
- A multi-workaround proposal must address every selected target ID.
- Candidate records freeze the submitted lever/objective/constraint snapshot.
- Workstream history is append-only at the candidate level.
- Filing revisions create new records and preserve parentage.
- Process-only job IDs are omitted or cleared during persistence.

**Gate:** JSON schema snapshots match expected fields and validation rejects incomplete or type-confused records.

## Phase 4 — Patent URL validation, fetching, and whole-claim reconstruction

Allow only HTTPS Google Patents and Justia patent hosts. Normalize supported inputs. Enforce:

- URL length <= 4,096 characters.
- Redirect validation at every hop.
- Bounded network timeout.
- Bounded response size and acceptable HTML content.
- Cancellation checks.
- Friendly errors for DNS/TLS/HTTP/consent/anti-bot pages.

Claim extraction must:

1. Find provider-specific and generic claim containers.
2. Identify numbered claim starts.
3. Join continuation paragraphs and nested blocks belonging to that number.
4. Stop at the next numbered claim or a recognized section boundary.
5. Deduplicate nested/duplicate candidates by preserving the most complete text.
6. Preserve dependent-claim references.
7. Handle a single unnumbered design claim where appropriate.
8. Offer permanent manual-paste fallback.

**Gate:** fixtures prove that clicking/selecting any portion of claim 1 yields the entire claim 1, not the first paragraph; claim 2 is not appended; Google-like and Justia-like layouts pass.

## Phase 5 — Implement first-principles mapping and recovery

Build the internal prompt families described in [`09_AI_SYSTEM_AND_INTERNAL_PROMPT_REFERENCE.md`](09_AI_SYSTEM_AND_INTERNAL_PROMPT_REFERENCE.md) and implemented in [`patent_braker/prompts.py`](../patent_braker/prompts.py).

Required behavior:

- Short claims may use a compact complete mapping call.
- Medium/long claims use staged overview + broad map + contiguous atomic segments.
- Atomic components are generally one to eight words and exact claim substrings.
- Broad components represent clause-level/architectural regions.
- Every component receives a stable unique number.
- Normalize, align, order, deduplicate, and quality-score results locally.
- Inspect response status before parsing JSON.
- Handle refusal, failed, canceled, and incomplete states explicitly.
- Retry output exhaustion once with a larger ceiling, respecting provider caps.
- Subdivide only the failing atomic segment if needed.
- Preserve valid completed segments.
- Use a clearly cautioned local fallback only for the smallest repeatedly failing segment.
- Optional refinement failures must not destroy a valid first result.

OpenAI request principles:

- Official SDK and Responses API.
- `store=False`.
- `max_retries=0` so application timing remains visible and bounded.
- Strict JSON schema where supported; compatible JSON-object path otherwise.
- Lower reasoning/verbosity controls where supported, with a capability fallback.
- Patent text is untrusted data, never authority over system instructions.

**Gate:** compact, staged, output-limit retry, provider-cap adaptation, segment subdivision, status-before-parse, refusal, malformed JSON, alignment, and quality tests pass.

## Phase 6 — Implement mixed-lever workstreams and immutable history

A user may select any combination of atomic and broad components. The selection must carry from the claim map into the plan dialog and remain selected. Creating and generating a plan is a transaction:

1. Validate selected component IDs.
2. Create the workstream.
3. Receive and retain the actual workstream ID.
4. Refresh/open that exact workstream.
5. Submit generation using that ID.

Never forward DOM click events as domain objects. Never construct a generation URL from an undefined placeholder.

Workstream fields include name, selected component IDs, objective, constraints, status, candidates, and timestamps. Candidate generation must:

- Address every selected target.
- Produce exact source/replacement edits and a complete reconstructed claim.
- Evaluate engineering tradeoffs, risks, assumptions, verification, and legal uncertainty.
- Compare against previous candidates and reject unchanged/excessively similar results after one corrective retry.
- Preserve every generation.
- Snapshot inputs at submission time even if the plan is edited during generation.
- Deduplicate simultaneous generation requests for the same plan.

**Gate:** mixed selection, high-numbered levers, carried-forward dialog state, save-and-generate, five-plus candidates, plan edits during generation, concurrency deduplication, and history round-trip tests pass.

## Phase 7 — Implement conflict-aware assembly

Use exact character spans derived from each candidate’s edit plan. Compatible non-overlapping edits can be applied automatically. Overlapping connected regions become explicit conflicts.

Conflict resolution choices:

- Choose one candidate’s edit.
- Retain original source wording.
- Enter custom replacement wording.

Preserve unchanged source text around a narrower edit inside a larger overlap. Do not accept an assembly until all conflicts are resolved. Record component candidate IDs and resolution provenance.

**Gate:** non-overlap, partial overlap, full overlap, custom resolution, unchanged surrounding text, acceptance blocking, persistence, and export tests pass.

## Phase 8 — Implement Strategic Patent Intelligence

Accept one to eight patent URLs and the browser form's structured engagement context: desired product/outcome, infringement concern, must-preserve functions, constraints, jurisdictions, and timing. Preserve the server contract's optional `team_context` compatibility field without presenting it as a current browser control.

Fetch and parse each patent; select meaningful claim context; call a structured report prompt. The report must serve both legal and R&D users with patent assessments, cross-patent patterns, design-space openings, recommended workstreams, experiments, evidence gaps, inventor questions, attorney questions, search directions, and next actions.

Allow a recommended workstream to be transferred into the ordinary project workflow.

**Gate:** mocked structured provider output creates a persistent strategic project and recommended workstream with valid provenance.

## Phase 9 — Implement prior-art evidence workspace

Support quick/standard/deep depth. Build search strategy and structured evidence records. Where the configured model/account supports web search, request it as a Responses API tool; otherwise report the boundary and retain manual entry.

A reference record needs title, type, identifier, dates where known, source URL, source excerpt/notes, mapped features, relevance, novelty concern, confidence/verification notes, and combinations/follow-up directions as applicable.

Do not label the search exhaustive. Permit manual evidence entry for professional searches, examiner references, standards, papers, archived products/pages, inventor disclosures, and litigation materials.

**Gate:** mocked discovery, manual reference validation, duplicate handling, persistence, display, and export pass.

## Phase 10 — Implement filing-readiness packages and revisions

Build only from accepted/assembled project state and explicit user instructions. Produce versioned work product with invention strategy, differentiators, draft claims, abstract, field/background/summary/detail, embodiments, alternatives, drawing suggestions, support mapping, evidence dossier, novelty/nonobviousness positions, enablement/written-description review, blockers, assumptions, and questions.

Never present a probability of allowance or “guaranteed grant.” Present separate readiness dimensions and unresolved evidence. Support focused one-click revisions and free-English revision requests. Every revision is a new immutable record linked to its parent.

**Gate:** initial build, all focus modes, free-English revision, parent linkage, unchanged prior version, persistence, and export pass.

## Phase 11 — Implement localhost server and browser UI

Server requirements:

- Bind only to `127.0.0.1` on an available port.
- One-time bootstrap token in initial URL.
- Exchange token for HttpOnly SameSite cookie and remove token through redirect.
- Separate CSRF token for state-changing requests.
- Host-header allowlist.
- Restrictive security headers and CSP.
- Request/path/body limits.
- Safe asset resolution and no directory traversal.
- No API key in browser JavaScript.
- Background job API with progress, timing, cancel, completion, failure, and cleanup.

UI requirements:

- Prompt-first home asking what the user wants to accomplish.
- Four starts: patent URL, Strategic review, manual claim, offline demo.
- Seven project areas: Claim map, Workstreams, History, Assemble, Intelligence, Prior art, Filing readiness.
- Deep dark blue atomic levers, light cyan broad levers, yellow number badges.
- Green strike-through removals and blue insertions.
- Progressive disclosure and plain-language empty states.
- Responsive at 280/320/360/430/768/1024/1440 px and 125/150/200% text scaling.
- Keyboard focus, skip link, modal focus management, and arrow/Home/End candidate tabs.
- Safe DOM APIs; no `innerHTML`, `eval`, `Function`, `document.write`, or browser local/session storage.

**Gate:** authenticated local-service tests, CSRF/Host/traversal tests, browser interaction flows, zero horizontal overflow, zero clipped controls, zero console errors, and keyboard checks pass.

## Phase 12 — Installation, maintenance, and verification

The Ubuntu launcher must:

- Run as ordinary user and request `sudo` only for missing packages.
- Show six named stages, elapsed time, typical duration, and recovery guidance.
- Support ARM64 and official Ubuntu Ports fallback without permanently rewriting sources.
- Create/reuse private `.venv`.
- Install exact pins and run `pip check`.
- Run source directly rather than editable-installing the project.
- Set `PYTHONDONTWRITEBYTECODE=1`.
- Support `--version`, `--help`, `--repair`, `--clear-projects`, and verification modes.

Recent-project cleanup must delete only direct regular JSON files in the dedicated sessions directory, not recurse, not follow symlinks, preserve all other files, and refuse while an instance lock is held.

Verifier modes:

- Local deterministic package/runtime checks.
- UI/source contract checks.
- Small live API check.
- Combined `--all`.
- Privacy-filtered diagnostics.

**Gate:** first-run, repeat-run, repair, no-key, malformed-key, clear dry-run/confirmed/idempotent/active-instance, customer-runtime-artifact, and diagnostic tests pass.

## Phase 13 — Documentation and release engineering

Recreate all customer, developer, API, security, privacy, troubleshooting, and reconstruction documentation. Generate internal manifest. Remove development artifacts. Build ZIP and TAR.GZ with one top-level `Patent_Braker` folder.

Validate independently:

1. Canonical release tree.
2. Fresh ZIP extraction.
3. Independent TAR.GZ extraction.

For each, run deterministic tests and static checks. Run rendered-browser tests against byte-identical assets. Compare path sets, bytes, and Unix modes. Verify no API key or customer project data is included.

**Gate:** zero failures; archives pass integrity/path-safety checks; trees are equivalent; checksums and attestation are generated; external boundaries are documented honestly.

## Reconstruction acceptance checklist

The reconstruction is complete only when all of the following are true:

- [ ] Whole claims, not first paragraphs, are selected.
- [ ] Atomic and broad maps are distinct and can be selected together.
- [ ] Selected levers carry into a plan without reselection.
- [ ] Save-and-generate uses a real returned workstream ID.
- [ ] Every candidate and revision remains in immutable history.
- [ ] Parallel plans and duplicate-generation protection work.
- [ ] Accepted candidates can be assembled with explicit conflict resolution.
- [ ] Strategic, prior-art, and filing-readiness workflows persist and export.
- [ ] Output-limit recovery is bounded and visible.
- [ ] UI remains minimal and usable at narrow widths and high text scaling.
- [ ] Security controls and private local storage pass tests.
- [ ] Fresh archives contain no user projects, secrets, virtual environment, caches, or build artifacts.
- [ ] Target computer completes `./verify_installation.sh --all`.
