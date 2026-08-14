# Product Requirements Document

## 1. Product identity

- **Display name:** Patent Braker
- **Folder name:** `Patent_Braker`
- **Python package/distribution:** `patent-braker` / `patent_braker`
- **Baseline version:** 5.2.0
- **Target operating system:** Ubuntu Linux
- **Minimum Python:** 3.10
- **Primary interface:** normal web browser opened by a private localhost Python process
- **Primary AI provider:** OpenAI Responses API through the official Python SDK
- **API-key source:** owner-controlled `OpenAI_API_Key` file containing exactly one key

## 2. Problem statement

Patent professionals and R&D teams need a disciplined way to reason about individual claim limitations, explore alternative technical implementations, preserve multiple lines of design work, assemble compatible changes, and connect those changes to prior-art and filing-readiness work. Existing approaches often mix legal issue spotting, engineering design, ad hoc notes, and draft language without durable provenance.

Patent Braker must turn a complete patent claim into an interactive design space while preserving the original text, exact selected limitations, candidate histories, assumptions, tradeoffs, and explicit uncertainty.

## 3. Product goals

1. Make complete patent claims understandable as atomic and architectural design variables.
2. Make technically meaningful alternatives easy to generate and compare without hiding tradeoffs.
3. Support coordinated changes across multiple selected atomic and broad limitations.
4. Preserve every generation and the exact design-plan snapshot that produced it.
5. Allow independent parallel workstreams and later deterministic claim assembly.
6. Make multi-patent strategy useful to both patent counsel and R&D.
7. Organize non-exhaustive prior-art evidence without fabricating sources.
8. Create versioned filing-readiness work product that exposes gaps rather than promising allowance.
9. Remain simple enough for nontechnical users through progressive disclosure.
10. Run reliably on Ubuntu without application-owned graphics dependencies.

## 4. Non-goals

- Rendering Google Patents or Justia inside an embedded browser.
- Providing a legal opinion.
- Guaranteeing non-infringement, freedom to operate, validity, patentability, or USPTO allowance.
- Replacing professional prior-art searching.
- Replacing inventor interviews, claim drafting by counsel, specification drafting review, or engineering verification.
- Operating as a remote multi-user SaaS server.
- Persisting browser cookies or API keys in front-end storage.
- Automatically transmitting every local project to a provider.

## 5. Primary personas

### 5.1 Patent attorney or agent

Needs complete claim text, precise limitation mapping, clear provenance, issue spotting, related-claim/equivalents cautions, evidence links, claim-support gaps, and editable work product for review.

### 5.2 R&D engineer or systems architect

Needs first-principles functions, dependencies, alternative mechanisms, implementation steps, measurable tradeoffs, failure modes, test plans, and the ability to run several design hypotheses in parallel.

### 5.3 Inventor or technical founder

Needs a visually simple workflow that explains what is being changed, why, what remains equivalent, what assumptions exist, and what facts counsel still needs.

### 5.4 Innovation/IP manager

Needs multiple project histories, evidence organization, repeatable workflows, readiness views, and customer-pilot controls without losing earlier candidate generations.

### 5.5 Customer-pilot administrator

Needs deterministic installation, version checking, API verification, safe diagnostics, cleanup, backup, and an explicit list of machine/account boundaries.

## 6. Jobs to be done

- “When I receive a patent URL, show me each complete claim rather than a partial paragraph.”
- “When I select a claim, break it into specific details and broader architectural levers.”
- “When I choose several levers, preserve them and generate one coordinated alternative that addresses all of them.”
- “When I generate many alternatives, keep every one with its exact inputs and status.”
- “When different workstreams change different claim regions, combine the accepted candidates safely.”
- “When edits overlap, make me choose rather than silently overwriting language.”
- “When several patents matter, connect claim patterns to my actual product goal and engineering constraints.”
- “When I review prior art, preserve the evidence, uncertainty, missing facts, and next searches.”
- “When I am preparing work for counsel, draft a structured package and let me request focused or plain-English revisions.”
- “When installation or AI work takes time, show me what is happening, how long it normally takes, and what to do when it stops.”

## 7. Functional requirements

### FR-001 — Supported entry modes

The home screen shall offer Review a patent, Strategic review, Paste claim text instead, and Try the offline demo.

### FR-002 — Patent URL validation

Only Google Patents and Justia patent-page URLs are accepted. URLs shall be normalized to HTTPS, fragments removed, credentials rejected, nonstandard ports rejected, and redirects revalidated.

### FR-003 — Complete claim reconstruction

The parser shall join continuation paragraphs belonging to a numbered claim, stop at the next claim or recognized section boundary, deduplicate nested/wrapper candidates, detect dependencies, and reject pages without usable claims.

### FR-004 — Manual fallback

The user shall be able to paste one complete claim directly when a provider page cannot be fetched or parsed.

### FR-005 — Two-level claim map

The map shall contain atomic components and broad components. Every component shall include an ID, exact claim text, short name, category, first-principles function, limiting reason, design lever, dependency notes, and granularity.

### FR-006 — Exact alignment

Every highlighted component shall map to a contiguous phrase in the actual claim. The local system shall order component IDs by claim position and identify unmatched/overlapping results.

### FR-007 — Mixed selection

The user shall be able to select up to 40 atomic and/or broad components in any mixture. Selection shall persist across map level changes, searches, rerenders, and entry into the plan dialog.

### FR-008 — Design plans/workstreams

A workstream shall preserve name, selected IDs, objective, constraints, status, candidate IDs, and timestamps. Older candidate snapshots shall not change when the plan is edited.

### FR-009 — Save and generate

Creating a new plan shall complete before generation begins. The UI shall use the actual returned workstream ID. Duplicate save and generate actions shall be idempotent or reuse the active job.

### FR-010 — Coordinated generation

A coordinated proposal shall address exactly every selected component ID. Overlapping selected levers shall be covered by one coordinated edit. Every edit shall use exact original claim text and produce coherent replacement text.

### FR-011 — Candidate quality and duplication

The system shall reject or retry unchanged, synonym-only, omitted-lever, overlapping-edit, or substantially duplicative candidates. It shall include implementation steps, tradeoffs, failure modes, verification tests, assumptions, and uncertainty.

### FR-012 — Immutable candidate history

Each candidate shall preserve generation number, plan ID, selected-component snapshot, objective snapshot, constraint snapshot, proposal, reconstructed claim, alignment warnings, status, notes, and timestamps.

### FR-013 — Parallel work

Several workstreams may have independent background jobs. One workstream may have no more than one queued/running coordinated generation job at a time. Different workstreams may run concurrently.

### FR-014 — Candidate review and explanation

The user shall mark candidates review/accepted/rejected, save notes, and request a methodical explanation focused on removed, inserted, or combined wording.

### FR-015 — Claim assembly

The user shall select accepted candidates and create an assembly. Non-overlapping edits shall apply deterministically. Overlapping edits from different candidates shall create explicit conflicts.

### FR-016 — Conflict resolution

Each conflict shall support selecting one candidate, entering custom exact wording, or preserving original text. An unresolved assembly cannot be accepted.

### FR-017 — Strategic Patent Intelligence

The system shall accept one to eight patent URLs and engagement information. Output shall include patent-specific assessments, cross-patent patterns, recommended workstreams, experiments, evidence gaps, prior-art directions, inventor/attorney questions, and next actions.

### FR-018 — Prior-art evidence

The user shall search against the original claim, an assembly, or custom text; choose quick/standard/deep depth; provide a custom focus; save evidence reports; and add manual references. References shall include source, identifier/date when available, mapped features, relevance, novelty concern, and verification notes.

### FR-019 — Filing-readiness package

An accepted assembly shall be required. The system shall create versioned packages with draft claims, specification sections, embodiments, alternatives, drawings, support matrix, prior-art dossier, novelty/nonobviousness positions, enablement/written-description review, blockers, questions, and readiness dimensions.

### FR-020 — Filing revision

A prior package shall remain immutable. A revision shall create a child version based on one-click improvement text or a free-English request.

### FR-021 — Background progress

Every long operation shall expose status, stage, percentage, elapsed time, typical duration, estimated finish, hard timeout, details, and cancelability where supported.

### FR-022 — Export

The user shall export complete case records as JSON and Markdown. Untrusted text shall be neutralized for Markdown/HTML control syntax.

### FR-023 — Recent projects

Sessions shall autosave to owner-private local storage when enabled. The home screen shall show a bounded recent list. Cleanup shall remove only safe regular JSON session files after confirmation and preserve unrelated data.

### FR-024 — Settings

Settings shall include model, API timeout, max output tokens, patent-page timeout, and autosave. Values shall be type-checked and clamped to documented bounds.

### FR-025 — Offline demo

The complete interface shall be usable without an API key or network using a synthetic project with analysis, workstreams, candidates, assembly, evidence, and filing package.

## 8. Nonfunctional requirements

### NFR-001 — Reliability

No long operation may depend on an indefinite UI spinner. Jobs shall have hard timeouts and discard late results after cancellation, timeout, or project revision.

### NFR-002 — Privacy

The service binds only to loopback. API keys remain in Python. Owner files use private permissions. No claim/provider body is logged.

### NFR-003 — Security

All mutations require authenticated cookie plus CSRF header. Host headers, paths, request sizes, redirects, content types, and stored filenames shall be validated.

### NFR-004 — Accessibility

Controls shall be keyboard usable; focus-visible states and modal focus trapping shall exist; text shall wrap at narrow widths and increased scaling; reduced-motion preference shall be honored.

### NFR-005 — Responsive design

The interface shall avoid horizontal document overflow at 280–1440 pixels and support 125–200% text scaling. Desktop grids shall stack or scroll intentionally rather than clip.

### NFR-006 — Portability

The automatic launcher targets Ubuntu, supports x86_64 and ARM64, and avoids GPU/display dependencies.

### NFR-007 — Reproducibility

Runtime dependencies shall be exactly pinned. Release archives shall include a file manifest and preserve executable/private modes.

### NFR-008 — Honest uncertainty

AI-generated scores and assessments must be presented as estimates. Prior-art discovery must be labeled non-exhaustive. Legal and technical review gates must remain visible.

## 9. Key limits

- Claim length: 60,000 characters.
- Source URL length: 4,096 characters.
- Local request body: 2 MB.
- Session file: 32 MB.
- Selected components per workstream: 40.
- Proposals per legacy component: 100.
- Workstream candidate IDs: up to 1,000 by schema.
- Strategic patent URLs: 8.
- Settings API timeout: 30–600 seconds.
- Max output tokens: 1,000–32,000; default 16,000.
- Patent timeout: 20–180 seconds.
- Job worker pool: four threads.

## 10. Release acceptance criteria

A release is acceptable only when:

1. Version strings, docs, package metadata, checksums, and archive names agree.
2. Source parses; shell and JavaScript syntax pass.
3. Deterministic/unit/integration/security tests pass.
4. Rendered visual tests run where the environment permits; environmental blockers are disclosed.
5. The API-key placeholder is empty and private.
6. No customer projects, `.venv`, caches, logs, build output, or secrets are packaged.
7. ZIP and TAR extract safely into one `Patent_Braker` folder.
8. Canonical, ZIP-extracted, and TAR-extracted trees match in path, bytes, and modes.
9. The download artifact exists before a link is presented.
10. External boundaries are clearly listed rather than represented as passed.
