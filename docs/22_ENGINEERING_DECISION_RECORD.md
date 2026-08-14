# Engineering Decision Record

This record captures the durable architectural decisions embodied in Patent Braker 5.2.0. It is normative for maintenance unless superseded by a dated replacement decision, corresponding tests, and updated documentation.

## Decision format

Each decision states the problem, chosen approach, rationale, consequences, and invariants that a future change must preserve or deliberately replace.

## EDR-001 — Normal-browser localhost architecture

**Problem.** Patent analysis requires a dense, responsive interface, but bundling a browser engine creates a large graphics/runtime dependency surface and platform-specific startup risk.

**Decision.** Serve a framework-free browser interface from a Python HTTP service bound to `127.0.0.1`. Open the authenticated page in the user's normal browser. Do not ship Qt, Qt WebEngine, an embedded Chromium runtime, EGL, Vulkan, or an application-owned GPU stack.

**Rationale.** The operating system browser already supplies mature rendering, zoom, accessibility, and graphics compatibility. A loopback service keeps the desktop workflow while removing an embedded renderer from the release.

**Consequences.** The terminal process must remain open. HTTP is acceptable only inside the loopback-only boundary. Remote or multi-user deployment is not supported by this architecture.

**Invariants.** Default binding remains loopback-only; browser bootstrap remains authenticated; Host and CSRF controls remain enforced; remote exposure requires a separate design and threat model.

## EDR-002 — Complete claim reconstruction before selection

**Problem.** Patent sites frequently split one numbered claim across multiple elements. Selecting only the first element yields incomplete analysis and invalid downstream edits.

**Decision.** Reconstruct each complete numbered claim by joining its continuation elements until the next numbered claim or recognized document boundary. Present only the reconstructed claim as the selection unit.

**Rationale.** Claim analysis, component alignment, and exact-span edits require a complete and stable source string.

**Consequences.** Patent-source adapters must handle provider-specific markup and a generic fallback. Website changes can still break extraction, so manual paste remains permanent.

**Invariants.** Continuations are joined; the next claim is excluded; dependency context is preserved; fetch size/time/redirect bounds remain enforced.

## EDR-003 — Two coordinated decomposition levels

**Problem.** Word-level decomposition exposes precise levers but can obscure system-level design space; clause-level decomposition exposes architecture but can be too broad for exact edits.

**Decision.** Maintain distinct atomic-detail and broad-architecture component sets, each aligned to exact claim text and assigned stable unique identifiers.

**Rationale.** The two views answer different engineering questions while sharing one source claim and one coordinated planning workflow.

**Consequences.** Selection state, numbering, search, chips, plan dialogs, generation requests, persistence, and exports must handle both levels simultaneously.

**Invariants.** No selected component is silently dropped; identifiers remain unique; source spans are locally validated; UI meaning does not depend on color alone.

## EDR-004 — Structured model output with local validation

**Problem.** Free-form model text is difficult to validate, align, persist, and safely apply to claims.

**Decision.** Request structured output through the OpenAI Responses API, validate it with Pydantic, and perform deterministic local normalization, exact-text alignment, coverage, similarity, and reconstruction checks before state mutation.

**Rationale.** External output is an untrusted proposal, not executable authority. Local validation makes failure visible and prevents malformed results from entering durable project state.

**Consequences.** Every model operation needs an explicit schema, error translation, token budget, progress range, and mocked failure matrix. Prompt and schema changes are version-coupled.

**Invariants.** Requests use `store=False`; SDK retries remain disabled; completion/refusal status is inspected before parsing; patent/user text is labeled as untrusted data; secrets and raw provider bodies are not logged.

## EDR-005 — Adaptive, bounded output recovery

**Problem.** Long claims can exhaust an operation's output budget before a complete structured map is returned.

**Decision.** Use compact mapping for suitable claims and a staged overview/broad/contiguous-atomic pipeline for larger claims. Retry output exhaustion with bounded ceilings, subdivide only the failing atomic section, preserve valid completed sections, and expose terminal failures.

**Rationale.** Recovery should increase completion probability without creating unbounded latency or discarding valid work.

**Consequences.** Progress reflects stages rather than a single opaque request. Provider limits and model capabilities remain external variables.

**Invariants.** Recovery is finite; provider/account/authentication failures are not hidden; optional refinement failure does not destroy a valid primary result.

## EDR-006 — Immutable candidate history

**Problem.** Engineering design-around work is comparative. Overwriting earlier alternatives removes decision evidence and makes later review unreliable.

**Decision.** Treat each submitted generation as an immutable candidate record linked to a workstream and frozen input snapshot. Allow review status and notes to evolve without replacing candidate content.

**Rationale.** Reviewers must be able to compare what was tried, why it was tried, and what was decided.

**Consequences.** Project size is bounded; candidate identifiers and workstream relationships must survive persistence/export; simultaneous duplicate submission is deduplicated.

**Invariants.** New generations append; plan edits do not retroactively change submitted candidate context; stale/canceled/timed-out job results cannot mutate current state.

## EDR-007 — Explicit conflict-aware assembly

**Problem.** Independently accepted alternatives may modify overlapping source spans. Automatically choosing one edit can corrupt claim grammar or conceal a substantive decision.

**Decision.** Apply non-overlapping exact-span edits deterministically. Convert connected overlaps into explicit conflicts offering candidate-specific, original-language, and custom resolutions. Block acceptance until every conflict is resolved.

**Rationale.** Overlap resolution is a professional judgment, not a safe default.

**Consequences.** Assembly records carry component candidates, warnings, conflicts, resolutions, and status. Custom wording must remain bounded and reviewable.

**Invariants.** Original text outside the resolved overlap remains unchanged; no conflict is silently resolved; accepted assemblies retain resolution provenance available in project state.

## EDR-008 — Local, owner-private persistence

**Problem.** Patent objectives, candidate designs, evidence notes, and filing drafts may be confidential. Browser storage and shared service storage are inappropriate for the single-user desktop boundary.

**Decision.** Keep canonical state in the Python process and persist versioned JSON sessions under the current user's XDG data directory using owner-private directories and atomic file replacement. Do not use `localStorage`, `sessionStorage`, or IndexedDB.

**Rationale.** Server-owned state supports validation, migration, bounded files, and one consistent deletion/backup model.

**Consequences.** Reinstalling or replacing the source folder does not remove saved projects. Operators must manage XDG data separately from the code archive.

**Invariants.** Session files are bounded and treated as untrusted on load; writes are atomic; transient job IDs are not durable truth; cleanup is narrowly scoped and does not follow symlinks.

## EDR-009 — Evidence-oriented professional boundaries

**Problem.** Patent scope, prior art, technical feasibility, and filing strategy require legal and technical judgment beyond generated analysis.

**Decision.** Present candidate content as hypotheses and drafts, keep source/evidence links and verification notes visible, describe prior-art search as non-exhaustive, and require attorney/inventor/engineering review gates.

**Rationale.** Useful work product must preserve uncertainty and make the next verification action clear.

**Consequences.** Product copy and exports must avoid guarantees of non-infringement, patentability, allowance, feasibility, safety, or commercial success.

**Invariants.** Legal notice remains visible; confidence language is bounded; source verification and professional review remain explicit.

## EDR-010 — Bounded concurrency with visible lifecycle

**Problem.** Model and network operations are slow enough that a single blocking workflow prevents useful parallel review and can appear frozen.

**Decision.** Use an in-memory four-worker job manager with queued/running/completed/failed/canceled states, progress, elapsed time, estimated completion, hard timeout, cancellation, and bounded retained history.

**Rationale.** Users can continue reviewing completed work while independent plans run, without introducing a persistent distributed queue.

**Consequences.** Jobs are process-local. Submission callbacks, state revision checks, and terminal cleanup must be idempotent.

**Invariants.** One active generation per workstream is reused; different workstreams may proceed in parallel; late or stale results are discarded.

## EDR-011 — Reproducible release evidence over narrative assurance

**Problem.** A release claim is not useful unless another engineer can reproduce the relevant check.

**Decision.** Keep exact dependency pins, deterministic tests, static checks, manifests, archive inspection, extraction reruns, and explicit environment boundaries. Do not convert an unexecuted check into a pass.

**Rationale.** Measured evidence scales better than informal confidence and makes release risk reviewable.

**Consequences.** Any source, documentation, screenshot, permission, or archive change invalidates earlier hashes and requires regeneration.

**Invariants.** Validation reports include dates, commands, results, and exclusions; live-provider, external-site, and rendered-browser checks remain separately identified.

## Superseding a decision

To supersede an EDR:

1. State the changed problem and threat/operational boundary.
2. Document alternatives and why the new choice is preferable.
3. Add or update tests before removing the old invariant.
4. Update architecture, operations, security/privacy, API/schema, and user documentation in the same change.
5. Record migration and rollback behavior.
6. Run the full applicable validation matrix and attach reproducible results.
