"""Pydantic schemas used for structured model output and local persistence."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


ComponentCategory = Literal[
    "structure",
    "material",
    "action",
    "relationship",
    "sequence",
    "constraint",
    "signal_or_data",
    "result",
    "other",
]


class ClaimComponent(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int = Field(ge=1)
    exact_text: str = Field(min_length=1, max_length=4000)
    short_name: str = Field(min_length=1, max_length=120)
    category: ComponentCategory = "other"
    first_principles_function: str = Field(min_length=1, max_length=4000)
    why_it_limits_the_claim: str = Field(min_length=1, max_length=4000)
    design_lever: str = Field(min_length=1, max_length=4000)
    dependency_notes: str = Field(default="", max_length=4000)
    granularity: Literal["granular", "broad"] = "granular"

    @field_validator("exact_text", "short_name", "first_principles_function", "why_it_limits_the_claim", "design_lever")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        return value.strip()

class GeneratedClaimComponent(BaseModel):
    """Concise provider-output shape used before data enters persistent sessions.

    The intentionally small field bounds keep large claim maps from spending the
    entire response budget on repetitive prose. The full persistent
    :class:`ClaimComponent` remains backwards compatible with earlier sessions.
    """

    model_config = ConfigDict(extra="forbid")

    exact_text: str = Field(min_length=1, max_length=1200)
    short_name: str = Field(min_length=1, max_length=100)
    category: ComponentCategory
    first_principles_function: str = Field(min_length=1, max_length=700)
    why_it_limits_the_claim: str = Field(min_length=1, max_length=700)
    design_lever: str = Field(min_length=1, max_length=700)
    dependency_notes: str = Field(min_length=1, max_length=500)

    @field_validator(
        "exact_text",
        "short_name",
        "first_principles_function",
        "why_it_limits_the_claim",
        "design_lever",
        "dependency_notes",
    )
    @classmethod
    def strip_generated_text(cls, value: str) -> str:
        return value.strip()

    def to_component(self, *, component_id: int, granularity: Literal["granular", "broad"]) -> ClaimComponent:
        return ClaimComponent(
            id=component_id,
            exact_text=self.exact_text,
            short_name=self.short_name,
            category=self.category,
            first_principles_function=self.first_principles_function,
            why_it_limits_the_claim=self.why_it_limits_the_claim,
            design_lever=self.design_lever,
            dependency_notes=self.dependency_notes,
            granularity=granularity,
        )


class GeneratedAtomicMap(BaseModel):
    """Bounded atomic map for one claim or one contiguous claim segment."""

    model_config = ConfigDict(extra="forbid")

    components: list[GeneratedClaimComponent] = Field(min_length=1, max_length=64)
    cautions: list[str] = Field(max_length=12)


class GeneratedOverviewBroadMap(BaseModel):
    """Small overview and broad-map response, separated from the atomic map."""

    model_config = ConfigDict(extra="forbid")

    claim_type: Literal["independent", "dependent", "uncertain"]
    plain_language_summary: str = Field(min_length=1, max_length=2400)
    intended_result: str = Field(min_length=1, max_length=1800)
    governing_principles: list[str] = Field(max_length=16)
    broad_components: list[GeneratedClaimComponent] = Field(min_length=1, max_length=20)
    inherited_limitations_warning: str = Field(max_length=1800)
    analysis_cautions: list[str] = Field(max_length=16)

    @field_validator("plain_language_summary", "intended_result")
    @classmethod
    def strip_overview_text(cls, value: str) -> str:
        return value.strip()


class GeneratedClaimAnalysis(BaseModel):
    """Compact one-request shape used only for genuinely short claims."""

    model_config = ConfigDict(extra="forbid")

    claim_type: Literal["independent", "dependent", "uncertain"]
    plain_language_summary: str = Field(min_length=1, max_length=2400)
    intended_result: str = Field(min_length=1, max_length=1800)
    governing_principles: list[str] = Field(max_length=16)
    components: list[GeneratedClaimComponent] = Field(min_length=1, max_length=64)
    broad_components: list[GeneratedClaimComponent] = Field(min_length=1, max_length=20)
    inherited_limitations_warning: str = Field(max_length=1800)
    analysis_cautions: list[str] = Field(max_length=16)

    @field_validator("plain_language_summary", "intended_result")
    @classmethod
    def strip_generated_overview_text(cls, value: str) -> str:
        return value.strip()


class ClaimAnalysis(BaseModel):
    model_config = ConfigDict(extra="ignore")

    claim_type: Literal["independent", "dependent", "uncertain"] = "uncertain"
    plain_language_summary: str = Field(min_length=1, max_length=8000)
    intended_result: str = Field(min_length=1, max_length=8000)
    governing_principles: list[str] = Field(default_factory=list, max_length=30)
    components: list[ClaimComponent] = Field(min_length=1, max_length=64)
    broad_components: list[ClaimComponent] = Field(default_factory=list, max_length=20)
    inherited_limitations_warning: str = Field(default="", max_length=8000)
    analysis_cautions: list[str] = Field(default_factory=list, max_length=30)
    quality_score: int = Field(default=0, ge=0, le=100)
    quality_notes: list[str] = Field(default_factory=list, max_length=30)

    @field_validator("components")
    @classmethod
    def normalize_component_ids(cls, value: list[ClaimComponent]) -> list[ClaimComponent]:
        for index, component in enumerate(value, start=1):
            component.id = index
            component.granularity = "granular"
        return value

    def normalize_all_ids(self) -> "ClaimAnalysis":
        next_id = 1
        for component in self.components:
            component.id = next_id
            component.granularity = "granular"
            next_id += 1
        for component in self.broad_components:
            component.id = next_id
            component.granularity = "broad"
            next_id += 1
        return self


class Tradeoff(BaseModel):
    model_config = ConfigDict(extra="ignore")

    dimension: str = Field(min_length=1, max_length=100)
    direction: Literal["better", "worse", "mixed", "neutral", "unknown"] = "unknown"
    detail: str = Field(min_length=1)


class WorkaroundProposal(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str = Field(min_length=1, max_length=180)
    targeted_component_id: int = Field(ge=1)
    removed_text: str = Field(min_length=1, max_length=4000)
    replacement_text: str = Field(min_length=1, max_length=8000)
    technical_mechanism: str = Field(min_length=1, max_length=12000)
    result_equivalence: str = Field(min_length=1, max_length=12000)
    implementation_steps: list[str] = Field(default_factory=list, max_length=30)
    benefits: list[str] = Field(default_factory=list, max_length=30)
    drawbacks: list[str] = Field(default_factory=list, max_length=30)
    tradeoffs: list[Tradeoff] = Field(default_factory=list, max_length=30)
    failure_modes: list[str] = Field(default_factory=list, max_length=30)
    verification_tests: list[str] = Field(default_factory=list, max_length=30)
    feasibility: Literal["high", "medium", "low", "uncertain"] = "uncertain"
    realism_score: int = Field(default=50, ge=0, le=100)
    claim_distinction_analysis: str = Field(min_length=1, max_length=12000)
    doctrine_of_equivalents_risk: str = Field(min_length=1, max_length=12000)
    related_claims_risk: str = Field(min_length=1, max_length=12000)
    bottom_line: str = Field(min_length=1, max_length=12000)

    @field_validator("removed_text", "replacement_text")
    @classmethod
    def strip_replacement_text(cls, value: str) -> str:
        return value.strip()


class DeepExplanation(BaseModel):
    model_config = ConfigDict(extra="ignore")

    subject: Literal["removed", "inserted", "combined"] = "combined"
    concise_comparison: str = Field(min_length=1)
    first_principles_reasoning: str = Field(min_length=1)
    implementation_detail: str = Field(min_length=1)
    performance_impact: str = Field(min_length=1)
    cost_and_manufacturability: str = Field(min_length=1)
    reliability_and_failure_modes: str = Field(min_length=1)
    validation_plan: list[str] = Field(default_factory=list)
    reasons_it_may_be_better: list[str] = Field(default_factory=list)
    reasons_it_may_be_worse: list[str] = Field(default_factory=list)
    uncertainty_and_legal_caution: str = Field(min_length=1)
    bottom_line: str = Field(min_length=1, max_length=12000)


# ---------------------------------------------------------------------------
# Multi-lever projects, history, assembly, strategy, evidence, and filing work
# ---------------------------------------------------------------------------

CandidateStatus = Literal["review", "accepted", "rejected"]
WorkstreamStatus = Literal["active", "paused", "complete", "archived"]
AssemblyStatus = Literal["draft", "needs_resolution", "ready", "accepted"]


class WorkaroundEdit(BaseModel):
    """One coordinated source-to-replacement edit in a multi-lever candidate.

    ``component_ids`` may contain more than one ID when a single coordinated
    replacement intentionally addresses overlapping atomic and broad levers.
    """

    model_config = ConfigDict(extra="forbid")

    component_ids: list[int] = Field(min_length=1, max_length=40)
    uses_consequential_context: bool = False
    removed_text: str = Field(min_length=1, max_length=12000)
    replacement_text: str = Field(min_length=1, max_length=16000)
    rationale: str = Field(min_length=1, max_length=8000)
    implementation_note: str = Field(min_length=1, max_length=8000)

    @field_validator("component_ids")
    @classmethod
    def normalize_component_ids(cls, value: list[int]) -> list[int]:
        cleaned: list[int] = []
        for item in value:
            number = int(item)
            if number < 1:
                raise ValueError("Component IDs must be positive integers.")
            if number not in cleaned:
                cleaned.append(number)
        return cleaned

    @field_validator("removed_text", "replacement_text", "rationale", "implementation_note")
    @classmethod
    def strip_edit_text(cls, value: str) -> str:
        return value.strip()


class MultiWorkaroundProposal(BaseModel):
    """A coordinated design-around that must cover every selected lever."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=220)
    targeted_component_ids: list[int] = Field(min_length=1, max_length=40)
    edits: list[WorkaroundEdit] = Field(min_length=1, max_length=30)
    technical_mechanism: str = Field(min_length=1, max_length=16000)
    result_equivalence: str = Field(min_length=1, max_length=16000)
    coverage_explanation: list[str] = Field(min_length=1, max_length=40)
    implementation_steps: list[str] = Field(min_length=1, max_length=40)
    benefits: list[str] = Field(max_length=40)
    drawbacks: list[str] = Field(max_length=40)
    tradeoffs: list[Tradeoff] = Field(max_length=30)
    failure_modes: list[str] = Field(max_length=40)
    verification_tests: list[str] = Field(min_length=1, max_length=40)
    assumptions: list[str] = Field(max_length=30)
    feasibility: Literal["high", "medium", "low", "uncertain"]
    realism_score: int = Field(ge=0, le=100)
    claim_distinction_analysis: str = Field(min_length=1, max_length=16000)
    doctrine_of_equivalents_risk: str = Field(min_length=1, max_length=16000)
    related_claims_risk: str = Field(min_length=1, max_length=16000)
    bottom_line: str = Field(min_length=1, max_length=16000)

    @field_validator("targeted_component_ids")
    @classmethod
    def normalize_target_ids(cls, value: list[int]) -> list[int]:
        result: list[int] = []
        for item in value:
            number = int(item)
            if number < 1:
                raise ValueError("Targeted component IDs must be positive integers.")
            if number not in result:
                result.append(number)
        return result

    @model_validator(mode="after")
    def every_target_must_be_addressed(self) -> "MultiWorkaroundProposal":
        addressed = {item for edit in self.edits for item in edit.component_ids}
        missing = [item for item in self.targeted_component_ids if item not in addressed]
        if missing:
            raise ValueError(f"Every selected design lever must be addressed; missing IDs: {missing}")
        extras = sorted(addressed.difference(self.targeted_component_ids))
        if extras:
            raise ValueError(f"Edits may not target unselected design levers: {extras}")
        return self


class CandidateRecord(BaseModel):
    """Immutable generated content plus mutable review metadata."""

    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=8, max_length=128)
    workstream_id: str = Field(min_length=8, max_length=128)
    generation_number: int = Field(ge=1, le=10000)
    selected_component_ids: list[int] = Field(min_length=1, max_length=40)
    component_snapshot: list[ClaimComponent] = Field(min_length=1, max_length=40)
    objective_snapshot: str = Field(default="", max_length=8000)
    constraints_snapshot: str = Field(default="", max_length=8000)
    proposal: MultiWorkaroundProposal
    candidate_claim: str = Field(min_length=1, max_length=120000)
    alignment_warnings: list[str] = Field(default_factory=list, max_length=50)
    status: CandidateStatus = "review"
    review_notes: str = Field(default="", max_length=20000)
    created_at: str = Field(min_length=1, max_length=80)
    updated_at: str = Field(min_length=1, max_length=80)


class Workstream(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=1, max_length=180)
    selected_component_ids: list[int] = Field(min_length=1, max_length=40)
    objective: str = Field(default="", max_length=8000)
    constraints: str = Field(default="", max_length=8000)
    status: WorkstreamStatus = "active"
    candidate_ids: list[str] = Field(default_factory=list, max_length=1000)
    active_job_ids: list[str] = Field(default_factory=list, max_length=100)
    created_at: str = Field(min_length=1, max_length=80)
    updated_at: str = Field(min_length=1, max_length=80)

    @field_validator("selected_component_ids")
    @classmethod
    def normalize_workstream_ids(cls, value: list[int]) -> list[int]:
        result: list[int] = []
        for item in value:
            number = int(item)
            if number < 1:
                raise ValueError("Selected component IDs must be positive integers.")
            if number not in result:
                result.append(number)
        return result


class ActivityEvent(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=8, max_length=128)
    event_type: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=240)
    detail: str = Field(default="", max_length=12000)
    workstream_id: str = Field(default="", max_length=128)
    candidate_id: str = Field(default="", max_length=128)
    assembly_id: str = Field(default="", max_length=128)
    report_id: str = Field(default="", max_length=128)
    created_at: str = Field(min_length=1, max_length=80)


class AssemblyConflictOption(BaseModel):
    model_config = ConfigDict(extra="ignore")

    candidate_id: str = Field(min_length=8, max_length=128)
    label: str = Field(min_length=1, max_length=240)
    replacement_text: str = Field(min_length=1, max_length=24000)


class AssemblyConflict(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=8, max_length=128)
    original_start: int = Field(ge=0)
    original_end: int = Field(ge=0)
    original_text: str = Field(min_length=1, max_length=24000)
    candidate_ids: list[str] = Field(min_length=2, max_length=50)
    options: list[AssemblyConflictOption] = Field(min_length=2, max_length=50)
    resolution: Literal["unresolved", "candidate", "custom", "original"] = "unresolved"
    selected_candidate_id: str = Field(default="", max_length=128)
    resolved_text: str = Field(default="", max_length=24000)


class ClaimAssembly(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=1, max_length=220)
    candidate_ids: list[str] = Field(min_length=1, max_length=100)
    assembled_claim: str = Field(min_length=1, max_length=120000)
    conflicts: list[AssemblyConflict] = Field(default_factory=list, max_length=100)
    warnings: list[str] = Field(default_factory=list, max_length=100)
    status: AssemblyStatus = "draft"
    accepted: bool = False
    created_at: str = Field(min_length=1, max_length=80)
    updated_at: str = Field(min_length=1, max_length=80)


class StrategicPatentAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_url: str = Field(min_length=1, max_length=4096)
    publication_number: str = Field(min_length=1, max_length=180)
    title: str = Field(min_length=1, max_length=800)
    claim_focus: str = Field(min_length=1, max_length=6000)
    concern_alignment: str = Field(min_length=1, max_length=6000)
    high_attention_limitations: list[str] = Field(max_length=30)
    design_space_openings: list[str] = Field(max_length=30)
    evidence_gaps: list[str] = Field(max_length=30)


class CrossPatentPattern(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pattern: str = Field(min_length=1, max_length=6000)
    patents_involved: list[str] = Field(min_length=1, max_length=20)
    legal_significance: str = Field(min_length=1, max_length=6000)
    engineering_implication: str = Field(min_length=1, max_length=6000)


class RecommendedWorkstream(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=220)
    objective: str = Field(min_length=1, max_length=6000)
    target_language_or_functions: list[str] = Field(min_length=1, max_length=30)
    technical_direction: str = Field(min_length=1, max_length=6000)
    validation_plan: list[str] = Field(min_length=1, max_length=30)
    attorney_review_questions: list[str] = Field(max_length=30)


class StrategicIntelligenceReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    executive_summary: str = Field(min_length=1, max_length=12000)
    product_goal_interpretation: str = Field(min_length=1, max_length=8000)
    patent_assessments: list[StrategicPatentAssessment] = Field(min_length=1, max_length=12)
    cross_patent_patterns: list[CrossPatentPattern] = Field(max_length=30)
    recommended_workstreams: list[RecommendedWorkstream] = Field(min_length=1, max_length=20)
    r_and_d_experiments: list[str] = Field(max_length=40)
    prior_art_search_directions: list[str] = Field(max_length=40)
    inventor_questions: list[str] = Field(max_length=40)
    attorney_questions: list[str] = Field(max_length=40)
    evidence_gaps: list[str] = Field(max_length=40)
    next_actions: list[str] = Field(min_length=1, max_length=40)
    legal_caution: str = Field(min_length=1, max_length=8000)


class StrategicReportRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=8, max_length=128)
    patent_urls: list[str] = Field(min_length=1, max_length=8)
    end_goal: str = Field(min_length=1, max_length=20000)
    infringement_concern: str = Field(min_length=1, max_length=20000)
    must_preserve: str = Field(default="", max_length=12000)
    constraints: str = Field(default="", max_length=12000)
    jurisdictions: str = Field(default="", max_length=2000)
    timing: str = Field(default="", max_length=2000)
    report: StrategicIntelligenceReport
    created_at: str = Field(min_length=1, max_length=80)


class PriorArtReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=1000)
    source_type: Literal["patent", "patent_application", "paper", "standard", "product", "web", "other"]
    url: str = Field(min_length=1, max_length=4096)
    identifier: str = Field(default="", max_length=300)
    publication_date: str = Field(default="", max_length=80)
    priority_date: str = Field(default="", max_length=80)
    applicant_or_author: str = Field(default="", max_length=500)
    summary: str = Field(min_length=1, max_length=8000)
    mapped_features: list[str] = Field(max_length=40)
    relevance: Literal["high", "medium", "low", "uncertain"]
    novelty_concern: str = Field(min_length=1, max_length=8000)
    verification_notes: str = Field(min_length=1, max_length=6000)


class PriorArtReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    search_scope: str = Field(min_length=1, max_length=8000)
    queries_run: list[str] = Field(min_length=1, max_length=80)
    references: list[PriorArtReference] = Field(max_length=100)
    feature_to_reference_analysis: list[str] = Field(max_length=80)
    possible_reference_combinations: list[str] = Field(max_length=50)
    missing_evidence: list[str] = Field(max_length=50)
    follow_up_searches: list[str] = Field(max_length=50)
    search_limitations: str = Field(min_length=1, max_length=8000)


class PriorArtReportRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=8, max_length=128)
    basis: Literal["original_claim", "assembly", "custom"]
    assembly_id: str = Field(default="", max_length=128)
    custom_focus: str = Field(default="", max_length=12000)
    depth: Literal["quick", "standard", "deep"] = "standard"
    report: PriorArtReport
    created_at: str = Field(min_length=1, max_length=80)


class FilingClaimDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(min_length=1, max_length=180)
    claim_text: str = Field(min_length=1, max_length=40000)
    strategic_purpose: str = Field(min_length=1, max_length=8000)
    support_notes: str = Field(min_length=1, max_length=8000)


class SupportMatrixRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim_element: str = Field(min_length=1, max_length=6000)
    specification_support: str = Field(min_length=1, max_length=8000)
    figure_support: str = Field(min_length=1, max_length=4000)
    gap_or_action: str = Field(min_length=1, max_length=6000)


class FilingPackage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    invention_title: str = Field(min_length=1, max_length=400)
    invention_strategy: str = Field(min_length=1, max_length=12000)
    technical_differentiators: list[str] = Field(min_length=1, max_length=40)
    independent_claims: list[FilingClaimDraft] = Field(min_length=1, max_length=10)
    dependent_claims: list[FilingClaimDraft] = Field(min_length=1, max_length=80)
    abstract: str = Field(min_length=1, max_length=4000)
    field: str = Field(min_length=1, max_length=8000)
    background: str = Field(min_length=1, max_length=16000)
    summary: str = Field(min_length=1, max_length=16000)
    detailed_description_outline: list[str] = Field(min_length=1, max_length=80)
    embodiments: list[str] = Field(min_length=1, max_length=80)
    alternative_implementations: list[str] = Field(max_length=80)
    drawing_recommendations: list[str] = Field(min_length=1, max_length=60)
    support_matrix: list[SupportMatrixRow] = Field(min_length=1, max_length=120)
    prior_art_dossier: list[str] = Field(max_length=100)
    novelty_positions: list[str] = Field(min_length=1, max_length=60)
    nonobviousness_positions: list[str] = Field(min_length=1, max_length=60)
    enablement_review: list[str] = Field(max_length=60)
    written_description_review: list[str] = Field(max_length=60)
    unresolved_blockers: list[str] = Field(max_length=60)
    inventor_questions: list[str] = Field(max_length=60)
    attorney_questions: list[str] = Field(max_length=60)
    readiness_dimensions: list[Tradeoff] = Field(min_length=1, max_length=30)
    legal_caution: str = Field(min_length=1, max_length=8000)


class FilingPackageRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=8, max_length=128)
    version: int = Field(ge=1, le=1000)
    parent_id: str = Field(default="", max_length=128)
    assembly_id: str = Field(default="", max_length=128)
    prior_art_report_ids: list[str] = Field(default_factory=list, max_length=100)
    revision_request: str = Field(default="", max_length=20000)
    package: FilingPackage
    created_at: str = Field(min_length=1, max_length=80)
