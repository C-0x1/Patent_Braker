# Background Job Lifecycle Reference

## Why jobs exist

Patent fetches and OpenAI operations can take seconds to minutes. The browser remains responsive by submitting bounded background work and polling a public job record.

## States

Typical states:

- queued
- running
- complete
- failed
- canceled
- timed_out

The exact public record can include operation title, technical stage, progress, elapsed time, typical range, estimated finish, hard-timeout information, details, result metadata, and safe error.

## Submission

Server route validates request/case/IDs first, then submits a closure to `JobManager`. Case state records the active job only when appropriate. For same-workstream candidate generation, an already active job is reused rather than duplicated.

## Progress

Worker code calls a progress reporter with stage/detail/percentage. The browser polls `/api/jobs/{id}`. Typical timing is advisory; hard timeout and terminal state are authoritative.

## Completion

On successful completion:

1. Result is schema-validated and normalized.
2. State mutation uses the original submission snapshot/revision guard.
3. Autosave commits canonical state atomically.
4. Active job pointer is cleared.
5. Job exposes completion.
6. Browser refreshes the canonical case.

## Cancellation, timeout, and stale results

Cancellation is cooperative. A transport call already in progress may return later, but canceled/timed-out/stale results are not permitted to mutate a changed case. Claim revision/submission revision guards prevent late output from attaching to the wrong claim/plan.

## Failure

The job records a user-safe error. Existing candidates/history remain. Terminal provider/account failures are not hidden behind fabricated local results. Optional mapping refinement can fail while preserving a valid first map.

## Cleanup

Completed jobs expire/prune. Job IDs are process-local and not durable project identity. Persisted files strip transient job fields.

## Integration guidance

- Poll no faster than necessary.
- Stop polling terminal states.
- Re-fetch case after completion.
- Do not assume job result contains full case.
- Use returned IDs exactly.
- Surface cancel/timeout accurately.
