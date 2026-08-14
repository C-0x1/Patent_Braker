# Internal Prompt and Schema Field Catalog

## Safety note

This document catalogs the application’s explicit prompt-construction interfaces and schemas for maintenance and reconstruction. The authoritative implementation is [`patent_braker/prompts.py`](../patent_braker/prompts.py).

## Prompt constructors

| Function | Lines | Role |
|---|---:|---|
| `claim_analysis_prompt` | 60–89 | Compact one-request map for a short claim. |
| `claim_overview_broad_prompt` | 92–113 | Small overview and broad-map request used for medium and long claims. |
| `atomic_segment_prompt` | 116–144 | Atomic map for one contiguous segment while retaining whole-claim context. |
| `atomic_segment_refinement_prompt` | 147–174 | Structured operation prompt |
| `claim_analysis_refinement_prompt` | 177–197 | Compact full-map refinement retained for short claims only. |
| `workaround_prompt` | 200–235 | Structured operation prompt |
| `workaround_refinement_prompt` | 238–261 | Structured operation prompt |
| `deep_explanation_prompt` | 264–287 | Structured operation prompt |
| `multi_workaround_prompt` | 291–356 | Structured operation prompt |
| `multi_explanation_prompt` | 359–377 | Structured operation prompt |
| `strategic_intelligence_prompt` | 380–395 | Structured operation prompt |
| `prior_art_prompt` | 398–426 | Structured operation prompt |
| `filing_package_prompt` | 429–461 | Structured operation prompt |

## Prompt-construction invariants

- Untrusted patent/user/generated text is marked as data.
- Exact output contract is tied to one Pydantic schema.
- Patent claim phrases requested as components must be verbatim and locally alignable.
- Candidate prompts must address every target component.
- Prior candidates are used as anti-duplication context, not as authoritative facts.
- Engineering and legal uncertainty must be stated honestly.
- Filing prompts must not guarantee issuance or invent unverified evidence.
- Prior-art prompts must preserve verification status and cannot claim exhaustive searching.

## Schema field reference

### `ActivityEvent`

Exact JSON schema for ActivityEvent.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `assembly_id` | no | `string` | default="" |
| `candidate_id` | no | `string` | default="" |
| `created_at` | yes | `string` |  |
| `detail` | no | `string` | default="" |
| `event_type` | yes | `string` |  |
| `id` | yes | `string` |  |
| `report_id` | no | `string` | default="" |
| `title` | yes | `string` |  |
| `workstream_id` | no | `string` | default="" |

Exact schema: `machine_readable/schemas/ActivityEvent.schema.json`

### `AssemblyConflict`

Exact JSON schema for AssemblyConflict.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `candidate_ids` | yes | `array` |  |
| `id` | yes | `string` |  |
| `options` | yes | `array` |  |
| `original_end` | yes | `integer` |  |
| `original_start` | yes | `integer` |  |
| `original_text` | yes | `string` |  |
| `resolution` | no | `string` | default="unresolved"; enum=unresolved, candidate, custom, original |
| `resolved_text` | no | `string` | default="" |
| `selected_candidate_id` | no | `string` | default="" |

Exact schema: `machine_readable/schemas/AssemblyConflict.schema.json`

### `AssemblyConflictOption`

Exact JSON schema for AssemblyConflictOption.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `candidate_id` | yes | `string` |  |
| `label` | yes | `string` |  |
| `replacement_text` | yes | `string` |  |

Exact schema: `machine_readable/schemas/AssemblyConflictOption.schema.json`

### `CandidateRecord`

Immutable generated content plus mutable review metadata.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `alignment_warnings` | no | `array` |  |
| `candidate_claim` | yes | `string` |  |
| `component_snapshot` | yes | `array` |  |
| `constraints_snapshot` | no | `string` | default="" |
| `created_at` | yes | `string` |  |
| `generation_number` | yes | `integer` |  |
| `id` | yes | `string` |  |
| `objective_snapshot` | no | `string` | default="" |
| `proposal` | yes | `$ref #/$defs/MultiWorkaroundProposal` |  |
| `review_notes` | no | `string` | default="" |
| `selected_component_ids` | yes | `array` |  |
| `status` | no | `string` | default="review"; enum=review, accepted, rejected |
| `updated_at` | yes | `string` |  |
| `workstream_id` | yes | `string` |  |

Exact schema: `machine_readable/schemas/CandidateRecord.schema.json`

### `ClaimAnalysis`

Exact JSON schema for ClaimAnalysis.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `analysis_cautions` | no | `array` |  |
| `broad_components` | no | `array` |  |
| `claim_type` | no | `string` | default="uncertain"; enum=independent, dependent, uncertain |
| `components` | yes | `array` |  |
| `governing_principles` | no | `array` |  |
| `inherited_limitations_warning` | no | `string` | default="" |
| `intended_result` | yes | `string` |  |
| `plain_language_summary` | yes | `string` |  |
| `quality_notes` | no | `array` |  |
| `quality_score` | no | `integer` | default=0 |

Exact schema: `machine_readable/schemas/ClaimAnalysis.schema.json`

### `ClaimAssembly`

Exact JSON schema for ClaimAssembly.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `accepted` | no | `boolean` | default=false |
| `assembled_claim` | yes | `string` |  |
| `candidate_ids` | yes | `array` |  |
| `conflicts` | no | `array` |  |
| `created_at` | yes | `string` |  |
| `id` | yes | `string` |  |
| `name` | yes | `string` |  |
| `status` | no | `string` | default="draft"; enum=draft, needs_resolution, ready, accepted |
| `updated_at` | yes | `string` |  |
| `warnings` | no | `array` |  |

Exact schema: `machine_readable/schemas/ClaimAssembly.schema.json`

### `ClaimComponent`

Exact JSON schema for ClaimComponent.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `category` | no | `string` | default="other"; enum=structure, material, action, relationship, sequence, constraint, signal_or_data, result, other |
| `dependency_notes` | no | `string` | default="" |
| `design_lever` | yes | `string` |  |
| `exact_text` | yes | `string` |  |
| `first_principles_function` | yes | `string` |  |
| `granularity` | no | `string` | default="granular"; enum=granular, broad |
| `id` | yes | `integer` |  |
| `short_name` | yes | `string` |  |
| `why_it_limits_the_claim` | yes | `string` |  |

Exact schema: `machine_readable/schemas/ClaimComponent.schema.json`

### `CrossPatentPattern`

Exact JSON schema for CrossPatentPattern.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `engineering_implication` | yes | `string` |  |
| `legal_significance` | yes | `string` |  |
| `patents_involved` | yes | `array` |  |
| `pattern` | yes | `string` |  |

Exact schema: `machine_readable/schemas/CrossPatentPattern.schema.json`

### `DeepExplanation`

Exact JSON schema for DeepExplanation.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `bottom_line` | yes | `string` |  |
| `concise_comparison` | yes | `string` |  |
| `cost_and_manufacturability` | yes | `string` |  |
| `first_principles_reasoning` | yes | `string` |  |
| `implementation_detail` | yes | `string` |  |
| `performance_impact` | yes | `string` |  |
| `reasons_it_may_be_better` | no | `array` |  |
| `reasons_it_may_be_worse` | no | `array` |  |
| `reliability_and_failure_modes` | yes | `string` |  |
| `subject` | no | `string` | default="combined"; enum=removed, inserted, combined |
| `uncertainty_and_legal_caution` | yes | `string` |  |
| `validation_plan` | no | `array` |  |

Exact schema: `machine_readable/schemas/DeepExplanation.schema.json`

### `FilingClaimDraft`

Exact JSON schema for FilingClaimDraft.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `claim_text` | yes | `string` |  |
| `label` | yes | `string` |  |
| `strategic_purpose` | yes | `string` |  |
| `support_notes` | yes | `string` |  |

Exact schema: `machine_readable/schemas/FilingClaimDraft.schema.json`

### `FilingPackage`

Exact JSON schema for FilingPackage.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `abstract` | yes | `string` |  |
| `alternative_implementations` | yes | `array` |  |
| `attorney_questions` | yes | `array` |  |
| `background` | yes | `string` |  |
| `dependent_claims` | yes | `array` |  |
| `detailed_description_outline` | yes | `array` |  |
| `drawing_recommendations` | yes | `array` |  |
| `embodiments` | yes | `array` |  |
| `enablement_review` | yes | `array` |  |
| `field` | yes | `string` |  |
| `independent_claims` | yes | `array` |  |
| `invention_strategy` | yes | `string` |  |
| `invention_title` | yes | `string` |  |
| `inventor_questions` | yes | `array` |  |
| `legal_caution` | yes | `string` |  |
| `nonobviousness_positions` | yes | `array` |  |
| `novelty_positions` | yes | `array` |  |
| `prior_art_dossier` | yes | `array` |  |
| `readiness_dimensions` | yes | `array` |  |
| `summary` | yes | `string` |  |
| `support_matrix` | yes | `array` |  |
| `technical_differentiators` | yes | `array` |  |
| `unresolved_blockers` | yes | `array` |  |
| `written_description_review` | yes | `array` |  |

Exact schema: `machine_readable/schemas/FilingPackage.schema.json`

### `FilingPackageRecord`

Exact JSON schema for FilingPackageRecord.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `assembly_id` | no | `string` | default="" |
| `created_at` | yes | `string` |  |
| `id` | yes | `string` |  |
| `package` | yes | `$ref #/$defs/FilingPackage` |  |
| `parent_id` | no | `string` | default="" |
| `prior_art_report_ids` | no | `array` |  |
| `revision_request` | no | `string` | default="" |
| `version` | yes | `integer` |  |

Exact schema: `machine_readable/schemas/FilingPackageRecord.schema.json`

### `GeneratedAtomicMap`

Bounded atomic map for one claim or one contiguous claim segment.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `cautions` | yes | `array` |  |
| `components` | yes | `array` |  |

Exact schema: `machine_readable/schemas/GeneratedAtomicMap.schema.json`

### `GeneratedClaimAnalysis`

Compact one-request shape used only for genuinely short claims.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `analysis_cautions` | yes | `array` |  |
| `broad_components` | yes | `array` |  |
| `claim_type` | yes | `string` | enum=independent, dependent, uncertain |
| `components` | yes | `array` |  |
| `governing_principles` | yes | `array` |  |
| `inherited_limitations_warning` | yes | `string` |  |
| `intended_result` | yes | `string` |  |
| `plain_language_summary` | yes | `string` |  |

Exact schema: `machine_readable/schemas/GeneratedClaimAnalysis.schema.json`

### `GeneratedClaimComponent`

Concise provider-output shape used before data enters persistent sessions.

The intentionally small field bounds keep large claim maps from spending the
entire response budget on repetitive prose. The full persistent
:class:`ClaimComponent` remains backwards compatible with earlier sessions.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `category` | yes | `string` | enum=structure, material, action, relationship, sequence, constraint, signal_or_data, result, other |
| `dependency_notes` | yes | `string` |  |
| `design_lever` | yes | `string` |  |
| `exact_text` | yes | `string` |  |
| `first_principles_function` | yes | `string` |  |
| `short_name` | yes | `string` |  |
| `why_it_limits_the_claim` | yes | `string` |  |

Exact schema: `machine_readable/schemas/GeneratedClaimComponent.schema.json`

### `GeneratedOverviewBroadMap`

Small overview and broad-map response, separated from the atomic map.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `analysis_cautions` | yes | `array` |  |
| `broad_components` | yes | `array` |  |
| `claim_type` | yes | `string` | enum=independent, dependent, uncertain |
| `governing_principles` | yes | `array` |  |
| `inherited_limitations_warning` | yes | `string` |  |
| `intended_result` | yes | `string` |  |
| `plain_language_summary` | yes | `string` |  |

Exact schema: `machine_readable/schemas/GeneratedOverviewBroadMap.schema.json`

### `MultiWorkaroundProposal`

A coordinated design-around that must cover every selected lever.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `assumptions` | yes | `array` |  |
| `benefits` | yes | `array` |  |
| `bottom_line` | yes | `string` |  |
| `claim_distinction_analysis` | yes | `string` |  |
| `coverage_explanation` | yes | `array` |  |
| `doctrine_of_equivalents_risk` | yes | `string` |  |
| `drawbacks` | yes | `array` |  |
| `edits` | yes | `array` |  |
| `failure_modes` | yes | `array` |  |
| `feasibility` | yes | `string` | enum=high, medium, low, uncertain |
| `implementation_steps` | yes | `array` |  |
| `realism_score` | yes | `integer` |  |
| `related_claims_risk` | yes | `string` |  |
| `result_equivalence` | yes | `string` |  |
| `targeted_component_ids` | yes | `array` |  |
| `technical_mechanism` | yes | `string` |  |
| `title` | yes | `string` |  |
| `tradeoffs` | yes | `array` |  |
| `verification_tests` | yes | `array` |  |

Exact schema: `machine_readable/schemas/MultiWorkaroundProposal.schema.json`

### `PriorArtReference`

Exact JSON schema for PriorArtReference.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `applicant_or_author` | no | `string` | default="" |
| `identifier` | no | `string` | default="" |
| `mapped_features` | yes | `array` |  |
| `novelty_concern` | yes | `string` |  |
| `priority_date` | no | `string` | default="" |
| `publication_date` | no | `string` | default="" |
| `relevance` | yes | `string` | enum=high, medium, low, uncertain |
| `source_type` | yes | `string` | enum=patent, patent_application, paper, standard, product, web, other |
| `summary` | yes | `string` |  |
| `title` | yes | `string` |  |
| `url` | yes | `string` |  |
| `verification_notes` | yes | `string` |  |

Exact schema: `machine_readable/schemas/PriorArtReference.schema.json`

### `PriorArtReport`

Exact JSON schema for PriorArtReport.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `feature_to_reference_analysis` | yes | `array` |  |
| `follow_up_searches` | yes | `array` |  |
| `missing_evidence` | yes | `array` |  |
| `possible_reference_combinations` | yes | `array` |  |
| `queries_run` | yes | `array` |  |
| `references` | yes | `array` |  |
| `search_limitations` | yes | `string` |  |
| `search_scope` | yes | `string` |  |

Exact schema: `machine_readable/schemas/PriorArtReport.schema.json`

### `PriorArtReportRecord`

Exact JSON schema for PriorArtReportRecord.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `assembly_id` | no | `string` | default="" |
| `basis` | yes | `string` | enum=original_claim, assembly, custom |
| `created_at` | yes | `string` |  |
| `custom_focus` | no | `string` | default="" |
| `depth` | no | `string` | default="standard"; enum=quick, standard, deep |
| `id` | yes | `string` |  |
| `report` | yes | `$ref #/$defs/PriorArtReport` |  |

Exact schema: `machine_readable/schemas/PriorArtReportRecord.schema.json`

### `RecommendedWorkstream`

Exact JSON schema for RecommendedWorkstream.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `attorney_review_questions` | yes | `array` |  |
| `name` | yes | `string` |  |
| `objective` | yes | `string` |  |
| `target_language_or_functions` | yes | `array` |  |
| `technical_direction` | yes | `string` |  |
| `validation_plan` | yes | `array` |  |

Exact schema: `machine_readable/schemas/RecommendedWorkstream.schema.json`

### `StrategicIntelligenceReport`

Exact JSON schema for StrategicIntelligenceReport.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `attorney_questions` | yes | `array` |  |
| `cross_patent_patterns` | yes | `array` |  |
| `evidence_gaps` | yes | `array` |  |
| `executive_summary` | yes | `string` |  |
| `inventor_questions` | yes | `array` |  |
| `legal_caution` | yes | `string` |  |
| `next_actions` | yes | `array` |  |
| `patent_assessments` | yes | `array` |  |
| `prior_art_search_directions` | yes | `array` |  |
| `product_goal_interpretation` | yes | `string` |  |
| `r_and_d_experiments` | yes | `array` |  |
| `recommended_workstreams` | yes | `array` |  |

Exact schema: `machine_readable/schemas/StrategicIntelligenceReport.schema.json`

### `StrategicPatentAssessment`

Exact JSON schema for StrategicPatentAssessment.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `claim_focus` | yes | `string` |  |
| `concern_alignment` | yes | `string` |  |
| `design_space_openings` | yes | `array` |  |
| `evidence_gaps` | yes | `array` |  |
| `high_attention_limitations` | yes | `array` |  |
| `publication_number` | yes | `string` |  |
| `source_url` | yes | `string` |  |
| `title` | yes | `string` |  |

Exact schema: `machine_readable/schemas/StrategicPatentAssessment.schema.json`

### `StrategicReportRecord`

Exact JSON schema for StrategicReportRecord.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `constraints` | no | `string` | default="" |
| `created_at` | yes | `string` |  |
| `end_goal` | yes | `string` |  |
| `id` | yes | `string` |  |
| `infringement_concern` | yes | `string` |  |
| `jurisdictions` | no | `string` | default="" |
| `must_preserve` | no | `string` | default="" |
| `patent_urls` | yes | `array` |  |
| `report` | yes | `$ref #/$defs/StrategicIntelligenceReport` |  |
| `timing` | no | `string` | default="" |

Exact schema: `machine_readable/schemas/StrategicReportRecord.schema.json`

### `SupportMatrixRow`

Exact JSON schema for SupportMatrixRow.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `claim_element` | yes | `string` |  |
| `figure_support` | yes | `string` |  |
| `gap_or_action` | yes | `string` |  |
| `specification_support` | yes | `string` |  |

Exact schema: `machine_readable/schemas/SupportMatrixRow.schema.json`

### `Tradeoff`

Exact JSON schema for Tradeoff.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `detail` | yes | `string` |  |
| `dimension` | yes | `string` |  |
| `direction` | no | `string` | default="unknown"; enum=better, worse, mixed, neutral, unknown |

Exact schema: `machine_readable/schemas/Tradeoff.schema.json`

### `WorkaroundEdit`

One coordinated source-to-replacement edit in a multi-lever candidate.

``component_ids`` may contain more than one ID when a single coordinated
replacement intentionally addresses overlapping atomic and broad levers.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `component_ids` | yes | `array` |  |
| `implementation_note` | yes | `string` |  |
| `rationale` | yes | `string` |  |
| `removed_text` | yes | `string` |  |
| `replacement_text` | yes | `string` |  |
| `uses_consequential_context` | no | `boolean` | default=false |

Exact schema: `machine_readable/schemas/WorkaroundEdit.schema.json`

### `WorkaroundProposal`

Exact JSON schema for WorkaroundProposal.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `benefits` | no | `array` |  |
| `bottom_line` | yes | `string` |  |
| `claim_distinction_analysis` | yes | `string` |  |
| `doctrine_of_equivalents_risk` | yes | `string` |  |
| `drawbacks` | no | `array` |  |
| `failure_modes` | no | `array` |  |
| `feasibility` | no | `string` | default="uncertain"; enum=high, medium, low, uncertain |
| `implementation_steps` | no | `array` |  |
| `realism_score` | no | `integer` | default=50 |
| `related_claims_risk` | yes | `string` |  |
| `removed_text` | yes | `string` |  |
| `replacement_text` | yes | `string` |  |
| `result_equivalence` | yes | `string` |  |
| `targeted_component_id` | yes | `integer` |  |
| `technical_mechanism` | yes | `string` |  |
| `title` | yes | `string` |  |
| `tradeoffs` | no | `array` |  |
| `verification_tests` | no | `array` |  |

Exact schema: `machine_readable/schemas/WorkaroundProposal.schema.json`

### `Workstream`

Exact JSON schema for Workstream.

| Field | Required | Type/shape | Description/default |
|---|---|---|---|
| `active_job_ids` | no | `array` |  |
| `candidate_ids` | no | `array` |  |
| `constraints` | no | `string` | default="" |
| `created_at` | yes | `string` |  |
| `id` | yes | `string` |  |
| `name` | yes | `string` |  |
| `objective` | no | `string` | default="" |
| `selected_component_ids` | yes | `array` |  |
| `status` | no | `string` | default="active"; enum=active, paused, complete, archived |
| `updated_at` | yes | `string` |  |

Exact schema: `machine_readable/schemas/Workstream.schema.json`

## Generated versus persisted models

Generated-output models are deliberately smaller/stricter structures expected from OpenAI. The application converts them into canonical project models after status checks, Pydantic validation, exact-phrase alignment, normalization, deduplication, quality review, and identifier assignment. Never persist unvalidated provider JSON directly.
