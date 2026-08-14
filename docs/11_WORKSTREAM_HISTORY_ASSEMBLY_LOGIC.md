# Design Workstreams, Immutable History, and Claim Assembly

## 1. Core distinction

Patent Braker separates current plan configuration, the immutable submitted generation snapshot, and the immutable candidate result. Changing a plan after generation must never rewrite what earlier candidates were generated from.

## 2. Mixed selection

A workstream can contain up to 40 unique whole-number IDs in any atomic/broad combination. UI selection persists across atomic/broad tabs, search/filter changes, high-numbered IDs, and the plan-dialog transition. Counts by type remain visible.

The front-end button helper invokes plan-opening callbacks without forwarding the DOM click event as data, preventing an event object from being mistaken for a workstream.

## 3. Workstream contents

A workstream stores ID, name, selected component IDs, objective, constraints, status, candidate IDs, transient active job IDs, and timestamps. At least one current-map component is required.

## 4. Save plan and Save and generate

Correct save-and-generate sequence:

1. Guard/disable duplicate submission.
2. POST the plan.
3. Read the actual returned `workstream.id`.
4. Refresh case state.
5. POST `/workstreams/{actual_id}/generate`.
6. Poll the returned job.
7. Refresh and display the candidate under the correct plan.

Never use an undefined, click-event-derived, optimistic, or stale client-only ID.

## 5. Updates and snapshots

Plan updates can change name, selected IDs, objective, constraints, or status. Candidate records preserve their own selected-ID/objective/constraints snapshot, so edits during generation do not rewrite provenance.

## 6. Concurrency and idempotency

The server uses a generation lock to atomically check/register an active same-workstream job. Rapid duplicate HTTP requests reuse one job and produce one candidate. Different workstreams can run independently up to the four-worker JobManager limit. The browser uses one polling loop and terminal notification per job.

## 7. Candidate record

Each coordinated candidate includes ID, title, parent workstream, generation number, selected-ID snapshot, objective/constraints snapshots, structured proposal/edit plan, reconstructed complete claim, alignment warnings, review status, notes, and timestamps.

A new generation never replaces a prior candidate. Rejected candidates remain history. Accepted candidates become assembly-eligible.

## 8. History

History aggregates every plan and candidate, input snapshots, statuses/notes, assemblies and provenance, strategic reports, prior-art reports/manual references, filing versions, and activity events. It supports many generations for the same section and separate histories for different sections/workstreams.

## 9. Edit validation

Each edit maps exact source wording to replacement wording and a source span. Before persistence, the application verifies source presence/range consistency, internal nonconflict, selected-lever coverage, and complete claim reconstruction.

## 10. Assembly

Accepted candidates are sorted into connected overlap groups. Nonoverlapping edits apply deterministically. Overlapping edits create explicit conflict records retaining original source and candidate/workstream provenance.

### Partial overlap

A narrower candidate edit inside a larger edited region must preserve unchanged source surrounding the narrower edit.

### Complete overlap

Two candidates replace the same range differently.

### Chained overlap

A overlaps B and B overlaps C, so all belong to one connected conflict region even if A and C do not directly overlap.

## 11. Conflict resolution

A conflict can select a candidate, use custom replacement text, or keep original wording. An assembly cannot be accepted while unresolved conflicts remain.

## 12. Accepted assembly

Acceptance freezes the assembled claim and source candidate list for downstream filing-readiness work. It is not a finding of non-infringement, patentability, support, enablement, feasibility, or filing readiness without professional review.

## 13. Stale/transient state

Case revisions prevent late results from applying to incompatible claim state. Active job IDs are process-only and removed/cleared in persistence so reopened projects do not pretend old jobs are running.

## 14. Limits

- 40 selected IDs per workstream request.
- 100 candidate IDs per assembly request.
- 32 MB maximum persisted session.
- four concurrent workers.
- bounded histories through state/session rules.

## 15. Required regressions

Test atomic-only, broad-only, mixed, high-numbered IDs, search persistence, plan handoff, save-only, returned-ID save-and-generate, rapid double-click, concurrent duplicate requests, parallel workstreams, plan edit during generation, five-plus candidates, rejected history, nonoverlap, partial/full/chained overlaps, candidate/custom/original resolution, unresolved acceptance refusal, persistence round trip, transient job stripping, and stale revision.
