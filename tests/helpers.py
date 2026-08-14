from __future__ import annotations

from patent_braker.schemas import ClaimAnalysis, ClaimComponent, DeepExplanation, Tradeoff, WorkaroundProposal


def component(component_id: int = 1, text: str = "an optical emitter", *, granularity: str = "granular") -> ClaimComponent:
    return ClaimComponent(
        id=component_id,
        exact_text=text,
        short_name=text,
        category="structure",
        first_principles_function="Performs a required technical function.",
        why_it_limits_the_claim="The language expressly requires this feature.",
        design_lever="Replace the feature while retaining the intended result.",
        dependency_notes="Coordinate with adjacent stages.",
        granularity=granularity,
    )


def analysis(claim: str | None = None, *, granular_count: int = 9, broad_count: int = 3) -> ClaimAnalysis:
    claim = claim or (
        "1. A system comprising an optical emitter configured to transmit a coded pulse toward a target, "
        "a detector configured to receive a reflection, and a processor configured to calculate distance."
    )
    phrases = [
        "a system", "an optical emitter", "configured to transmit", "a coded pulse", "toward a target",
        "a detector", "configured to receive", "a reflection", "a processor", "configured to calculate", "distance",
    ]
    granular = [component(i + 1, phrases[i % len(phrases)]) for i in range(granular_count)]
    broad_phrases = [
        "an optical emitter configured to transmit a coded pulse toward a target",
        "a detector configured to receive a reflection",
        "a processor configured to calculate distance",
    ]
    broad = [component(granular_count + i + 1, broad_phrases[i % len(broad_phrases)], granularity="broad") for i in range(broad_count)]
    return ClaimAnalysis(
        claim_type="independent",
        plain_language_summary="Emits, detects, and computes a distance.",
        intended_result="Produce a distance estimate.",
        governing_principles=["propagation", "detection"],
        components=granular,
        broad_components=broad,
    ).normalize_all_ids()


def proposal(component_id: int = 1, *, replacement: str = "a passive illumination receiver", mechanism: str = "Uses ambient illumination and correlation.") -> WorkaroundProposal:
    return WorkaroundProposal(
        title="Passive sensing alternative",
        targeted_component_id=component_id,
        removed_text="an optical emitter",
        replacement_text=replacement,
        technical_mechanism=mechanism,
        result_equivalence="Produces a comparable target estimate through a different sensing path.",
        implementation_steps=["Select sensor", "Calibrate"],
        benefits=["Lower emitted power"],
        drawbacks=["Depends on ambient signal"],
        tradeoffs=[Tradeoff(dimension="latency", direction="mixed", detail="May require a longer integration period.")],
        failure_modes=["Low-light failure"],
        verification_tests=["Bench comparison"],
        feasibility="medium",
        realism_score=70,
        claim_distinction_analysis="Removes the active-emitter requirement from the selected language.",
        doctrine_of_equivalents_risk="Counsel must assess substantially-same-function/way/result risk.",
        related_claims_risk="Other claims may separately cover passive sensing.",
        bottom_line="Technically plausible but requires testing and legal review.",
    )


def explanation() -> DeepExplanation:
    return DeepExplanation(
        subject="combined",
        concise_comparison="The candidate trades active illumination for passive sensing.",
        first_principles_reasoning="Both approaches derive an observable correlated with target position.",
        implementation_detail="Use a sensitive array and calibrated correlation pipeline.",
        performance_impact="Potentially slower in low light.",
        cost_and_manufacturability="Removes an emitter but may require a better detector.",
        reliability_and_failure_modes="Ambient variation becomes a primary failure mode.",
        validation_plan=["Low-light testing"],
        reasons_it_may_be_better=["Lower emitted power"],
        reasons_it_may_be_worse=["Environmental sensitivity"],
        uncertainty_and_legal_caution="Engineering and legal conclusions remain uncertain.",
        bottom_line="Plausible subject to tests and counsel review.",
    )
