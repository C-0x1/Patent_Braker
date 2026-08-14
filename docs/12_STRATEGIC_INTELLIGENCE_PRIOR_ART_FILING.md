# Strategic Patent Intelligence, Prior Art, and Filing Readiness

## 1. Overview

These workspaces extend one-claim design ideation:

1. Strategic Patent Intelligence frames a multi-patent counsel/R&D problem.
2. Prior art organizes search directions, discovered leads, manual evidence, gaps, and mappings.
3. Patentability & Filing-Readiness creates versioned attorney/inventor draft work product from an accepted assembly and selected evidence.

They are decision-support and drafting systems, not legal opinions or grant guarantees.

## 2. Strategic inputs

One to eight supported patent URLs plus:

- `end_goal` (minimum 20 characters);
- `infringement_concern` (minimum 10 characters);
- `must_preserve`;
- technical/business `constraints`;
- `jurisdictions`;
- `timing`;
- `team_context`.

Server-side bounds limit every long field before provider transmission.

## 3. Strategic sequence

Validate/fetch each patent, reconstruct complete claims, build a structured brief, request analysis, create an anchor case from the first patent, select its first reconstructable claim, persist inputs/report, and allow recommendations to become workstreams after mapping/component selection.

## 4. Strategic output

The schema covers executive framing, per-patent assessments, cross-patent patterns, shared/divergent limitations, high-attention areas, design-space openings, recommended workstreams, R&D experiments, evidence gaps, inventor questions, attorney questions, search directions, next actions, assumptions, and cautions.

A recommendation is not automatically a claim design; it must be grounded in the selected claim map.

## 5. Prior-art modes and directions

Quick, standard, and deep modes can explore exact phrases/synonyms, functions, mechanisms, structures/topology, materials, classification/CPC, assignee/inventor/citations, date/jurisdiction, non-patent literature, products/public use/standards, and reference combinations. No mode guarantees completeness.

## 6. Evidence record

A report stores ID/time, search depth/target, structured report, queries/directions, references, feature mappings, novelty concerns, combinations, gaps, follow-ups, and manual additions. Every source URL, identifier, and date requires human verification before legal reliance.

## 7. Manual references

A Pydantic-validated `PriorArtReference` can preserve identifier, title, type, date, URL, excerpt/notes, mapped features, relevance, novelty characterization, and confidence/verification. It supports professional search reports, examiner citations, inventor materials, standards, archives, papers, products, litigation evidence, and sources not found automatically.

## 8. Evidence discipline

Distinguish source fact, model summary, model inference, user assertion, unverified lead, verified evidence, missing evidence, and attorney conclusion. A model statement that a source is relevant is not a legal finding of anticipation.

## 9. Filing prerequisites

An initial package requires an accepted assembly, candidate summaries, zero or more selected prior-art reports, and optional user context. A revision requires a parent package and nonempty revision request.

## 10. Filing content

The schema can include invention title/strategy/differentiators, independent and dependent claims, abstract, field, background, summary, detailed description, embodiments, alternatives, drawing recommendations, claim-support matrix, prior-art dossier, novelty/nonobviousness positions, enablement/written-description review, readiness dimensions, blockers, assumptions, inventor questions, and attorney questions.

## 11. Immutable revisions

Every `FilingPackageRecord` includes ID, version, parent ID, assembly ID, selected prior-art report IDs, revision request, timestamp, and structured package. A revision never overwrites its parent.

## 12. Improvement actions

Predefined actions can expand prior art, strengthen novelty/nonobviousness, add enablement/written-description support, expand dependent claims, add embodiments, or resolve blockers. Free-English requests should identify the deficiency, retained content, required evidence, and expected correction.

## 13. Review responsibilities

R&D/inventors verify technical accuracy, operability, alternatives possessed, parameters/edge cases, implementation, tests, drawings, and disclosure completeness. Patent counsel reviews scope/dependencies, support/antecedent basis, novelty/obviousness, priority/ownership/inventorship, disclosure duties, jurisdictional formalities, related matters, FTO as a separate analysis, and filing strategy.

## 14. Prohibited representations

Do not call the output guaranteed to issue, high-confidence allowance probability, exhaustive prior art, patentability/FTO/infringement opinion, privileged solely through tool use, or ready to file without qualified review.

## 15. Acceptance sequence

Map a claim, generate/accept compatible candidates, accept an assembly, create prior-art report, add manual reference, build initial package, inspect every section/support row, request predefined and free-English revisions, confirm parent/version history, and export the complete case.
