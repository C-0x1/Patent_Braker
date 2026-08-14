# Data Model and Persistence Reference

## 1. Domain model layers

Patent Braker separates:

1. **Provider-output models:** generated structured objects such as `GeneratedClaimAnalysis`.
2. **Normalized domain models:** `ClaimAnalysis`, `MultiWorkaroundProposal`, etc.
3. **Immutable records:** `CandidateRecord`, report records, filing-package records.
4. **Aggregate state:** `CaseState`.
5. **Public API representation:** includes computed spans/counts and transient job status.
6. **Persisted representation:** excludes transient job pointers and recomputable display data.

Exact JSON schemas are in `machine_readable/schemas/`.

## 2. ClaimComponent

Fields:

- `id` integer >=1.
- `exact_text` 1–4,000 chars.
- `short_name` 1–120 chars.
- `category`: structure, material, action, relationship, sequence, constraint, signal_or_data, result, other.
- `first_principles_function` 1–4,000 chars.
- `why_it_limits_the_claim` 1–4,000 chars.
- `design_lever` 1–4,000 chars.
- `dependency_notes` up to 4,000 chars.
- `granularity`: granular or broad.

IDs are rewritten sequentially in claim order after normalization. Broad IDs follow atomic IDs in the combined project namespace.

## 3. ClaimAnalysis

- Claim type.
- Plain-language summary.
- Intended result.
- Governing principles.
- Atomic components, maximum 64.
- Broad components, maximum 20.
- Inherited-limitations warning.
- Analysis cautions.
- Local quality score 0–100.
- Quality notes.

## 4. Workstream

A mutable planning object:

- ID.
- Name.
- 1–40 selected component IDs.
- Objective.
- Constraints.
- Status: active, paused, complete, archived.
- Candidate IDs.
- Active job IDs (transient; cleared during persistence/load).
- Created/updated timestamps.

## 5. MultiWorkaroundProposal

The coordinated engineering result contains:

- Title.
- Exact targeted component IDs.
- One or more `WorkaroundEdit` records.
- Coverage explanation for every selected lever.
- Technical mechanism and result equivalence.
- Implementation steps.
- Benefits/drawbacks/tradeoffs.
- Failure modes and verification tests.
- Assumptions.
- Feasibility and realism score.
- Literal distinction, equivalents risk, related-claim risk, bottom line.

Every selected ID must appear exactly once across edit component lists.

## 6. WorkaroundEdit

- One or more component IDs.
- `uses_consequential_context` flag.
- Exact contiguous removed source text.
- Replacement text.
- Rationale.
- Implementation note.

Consequential context permits adjacent original text only when needed for grammar, antecedent basis, or downstream references. Local logic validates the extended exact span.

## 7. CandidateRecord

Immutable generation snapshot:

- Candidate ID and workstream ID.
- Generation number.
- Selected component IDs.
- Deep-copied component snapshot.
- Objective and constraints snapshots.
- Proposal.
- Reconstructed candidate claim.
- Alignment warnings.
- Review/accepted/rejected status.
- Review notes.
- Created/updated timestamps.

The proposal/content does not mutate when the plan changes. Review fields can change.

## 8. Assembly models

`ClaimAssembly`:

- ID/name/candidate IDs.
- Assembled claim.
- Conflicts/warnings.
- Status: draft, needs_resolution, ready, accepted.
- Accepted flag/timestamps.

`AssemblyConflict`:

- Original span and text.
- Involved candidates.
- Candidate options.
- Resolution: unresolved, candidate, custom, original.
- Selected candidate/resolved text.

## 9. Strategic models

`StrategicIntelligenceReport` includes executive summary, goal interpretation, patent assessments, cross-patent patterns, recommended workstreams, experiments, prior-art directions, inventor/attorney questions, evidence gaps, next actions, and legal caution.

`StrategicReportRecord` preserves the submitted URLs and engagement fields plus result/timestamp.

## 10. Prior-art models

`PriorArtReference` is evidence-focused and includes source type, title, URL, identifiers/dates, mapped features, relevance, novelty concern, confidence, and verification notes.

`PriorArtReport` includes search strategy/queries, references, possible combinations, missing evidence, follow-up searches, summary, and non-exhaustive warning.

`PriorArtReportRecord` preserves basis, assembly, focus, depth, result, and timestamp.

## 11. Filing models

`FilingPackage` includes:

- Invention title/strategy.
- Technical differentiators.
- Independent/dependent `FilingClaimDraft` records.
- Abstract/field/background/summary.
- Detailed description outline.
- Embodiments/alternatives/drawings.
- `SupportMatrixRow` records.
- Prior-art dossier.
- Novelty/nonobviousness positions.
- Enablement/written-description review.
- Blockers/questions.
- Readiness tradeoffs and legal caution.

`FilingPackageRecord` preserves version, parent ID, assembly ID, evidence report IDs, user context, revision request, package, timestamp.

## 12. CaseState

Public and persisted keys are demonstrated in:

- `reference/demo_project_public.json`
- `reference/demo_project_persisted.json`

Persisted state includes patent, selected claim, analysis, legacy proposals/explanations, workstreams, candidates, assemblies, strategic reports, prior-art reports, filing packages, activity, revision, and timestamps.

Public state additionally includes computed component spans, counts, persistence warning, and process-only job pointers.

## 13. Session filename and location

Sessions are stored under:

```text
${XDG_DATA_HOME:-~/.local/share}/Patent_Braker/sessions
```

Filenames are generated from safe project metadata and validated on load. Recent-session operations reject traversal, symlinks, non-regular files, oversized files, malformed JSON, and unsafe payloads.

## 14. Size and collection limits

- Session file: 32 MB.
- Claim: 60,000 chars.
- Candidate claim: 120,000 chars by schema.
- Workstream selected components: 40.
- Candidate component snapshot: 40.
- Workstream candidate IDs: 1,000.
- Assembly candidate IDs: 100.
- Conflicts: 100.
- Activity and other collections are bounded during migration/public operations.

## 15. Atomic writes

`secure_io.atomic_write_text`:

1. Ensures parent private directory.
2. Creates a unique temporary file in that directory.
3. Writes UTF-8 text.
4. Flushes and `fsync`s.
5. Applies private mode.
6. Atomically replaces target.
7. Attempts directory `fsync`.
8. Removes temporary file on failure.

## 16. Migration

Loading does not blindly trust historic JSON. It:

- Checks file size and object type.
- Applies bounded legacy-payload extraction.
- Parses model lists/mappings with limits.
- Sanitizes source URLs.
- Migrates legacy proposals into newer structures where supported.
- Clears transient job IDs.
- Uses defaults for absent fields.
- Rejects unsupported or unsafe content.

## 17. Revision semantics

The case revision changes when the selected claim/analysis context changes. Provider jobs save only when expected revision still matches. Candidate status/notes and other compatible mutations are handled by store methods with explicit validation.

## 18. Recent-project clearing

Cleanup enumerates only direct regular `.json` entries. It skips or refuses symlinks and unsafe paths, checks the instance lock, and preserves all other data. The UI and shell both use the same maintenance layer.
